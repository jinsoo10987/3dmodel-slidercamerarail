"""Generate labeled CAD technical diagrams for ASSEMBLY.md into `docs/images/`.

Uses analytical Z-buffered triangle projection (painter's algorithm over rotated
view-space triangles) on live CadQuery solids from `assembly.py` and `parts/` so
every assembly graphic matches exact repo geometry with zero depth-sorting glitches.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Iterable

import cadquery as cq
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np

import assembly
import params

DOCS_IMG_DIR = Path(__file__).resolve().parent / "docs" / "images"

# Color palette aligned with assembly.py & pack_plates.py (RGB tuples 0..1)
COLORS: dict[str, tuple[float, float, float]] = {
    "charcoal": (0.23, 0.26, 0.30),
    "clamp": (0.28, 0.32, 0.38),
    "blue": (0.18, 0.48, 0.78),
    "teal": (0.20, 0.54, 0.68),
    "orange": (0.88, 0.38, 0.14),
    "red": (0.82, 0.20, 0.22),
    "green": (0.25, 0.62, 0.45),
    "green_light": (0.32, 0.72, 0.55),
    "yellow": (0.90, 0.72, 0.15),
    "tpu": (0.15, 0.15, 0.18),
    "silver": (0.62, 0.65, 0.70),
    "brass": (0.83, 0.67, 0.25),
    "osb": (0.76, 0.62, 0.42),
    "wood": (0.72, 0.58, 0.40),
    "camera": (0.14, 0.15, 0.18),
    "usb": (0.15, 0.72, 0.92),
    "fov": (0.95, 0.70, 0.20),
}


def _view_matrix(azim_deg: float, elev_deg: float) -> np.ndarray:
    """Return 3x3 rotation matrix mapping world (X, Y, Z) -> view (right, up, depth)."""
    # Right-handed screen coords: world Z generally points +up.
    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    # Step 1: rotate around Z by -azim so view looks along rotated +Y (or -Y)
    rz = np.array(
        [
            [math.cos(az), -math.sin(az), 0.0],
            [math.sin(az), math.cos(az), 0.0],
            [0.0, 0.0, 1.0],
        ]
    )
    # Step 2: map rotated (X, Y, Z) -> screen (u=X, v=Z, d=-Y), then tilt by elev around screen u
    base = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0],
            [0.0, -1.0, 0.0],
        ]
    )
    rx = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, math.cos(el), math.sin(el)],
            [0.0, -math.sin(el), math.cos(el)],
        ]
    )
    return rx @ base @ rz


def _tessellate_for_view(
    items: Iterable[tuple[cq.Workplane, tuple[float, float, float], float]],
    rot: np.ndarray,
    tol: float = 0.22,
) -> tuple[list[np.ndarray], list[tuple[float, float, float, float]], list[float]]:
    """Collect shaded 2D projected polygons + view depths for painter sorting."""
    polys: list[np.ndarray] = []
    face_colors: list[tuple[float, float, float, float]] = []
    depths: list[float] = []

    light_dir = np.array([0.38, 0.55, 0.74])
    light_dir /= np.linalg.norm(light_dir)

    for wp, rgb, alpha in items:
        raw_v, raw_t = wp.val().tessellate(tol)
        if not raw_t:
            continue
        v_world = np.array([[float(v.x), float(v.y), float(v.z)] for v in raw_v], dtype=float)
        v_view = v_world @ rot.T  # (N, 3): col 0=u (right), col 1=v (up), col 2=depth (toward viewer)
        tris = np.array(raw_t, dtype=int)

        p0 = v_view[tris[:, 0]]
        p1 = v_view[tris[:, 1]]
        p2 = v_view[tris[:, 2]]
        normals = np.cross(p1 - p0, p2 - p0)
        lens = np.linalg.norm(normals, axis=1)

        # Keep front-facing triangles (nz > 0) and translucent reference boxes (all faces if alpha < 0.5)
        keep = (lens > 1e-8) & ((normals[:, 2] > 0.0) if alpha >= 0.5 else np.ones(len(tris), dtype=bool))
        if not np.any(keep):
            continue

        p0_k = p0[keep]
        p1_k = p1[keep]
        p2_k = p2[keep]
        n_k = normals[keep] / lens[keep, None]
        if alpha < 0.5:
            n_k = np.where(n_k[:, 2:3] < 0, -n_k, n_k)

        tri_uv = np.stack([p0_k[:, :2], p1_k[:, :2], p2_k[:, :2]], axis=1)
        tri_z = (p0_k[:, 2] + p1_k[:, 2] + p2_k[:, 2]) / 3.0
        if alpha < 0.5:
            tri_z = tri_z - 5.0  # slight bias behind solid edges

        # Smooth Lambertian + ambient CAD shading
        ndotl = np.clip(n_k @ light_dir, 0.0, 1.0)
        shade = 0.42 + 0.58 * ndotl
        r, g, b = rgb

        for idx in range(len(tri_uv)):
            s = float(shade[idx])
            polys.append(tri_uv[idx])
            face_colors.append((min(1.0, r * s), min(1.0, g * s), min(1.0, b * s), alpha))
            depths.append(float(tri_z[idx]))

    return polys, face_colors, depths


def _render_scene(
    ax: plt.Axes,
    items: list[tuple[cq.Workplane, tuple[float, float, float], float]],
    azim_deg: float,
    elev_deg: float,
    pad_frac: float = 0.14,
    xlim_pad: tuple[float, float] = (0.0, 0.0),
    ylim_pad: tuple[float, float] = (0.0, 0.0),
    extra_lines: list[tuple[tuple[float, float, float], tuple[float, float, float], dict]] | None = None,
) -> tuple[callable, tuple[float, float], tuple[float, float]]:
    """Render a 3D scene onto 2D axes and return a `proj((x,y,z)) -> (u,v)` helper."""
    rot = _view_matrix(azim_deg, elev_deg)
    polys, face_colors, depths = _tessellate_for_view(items, rot)

    order = np.argsort(depths)
    sorted_polys = [polys[i] for i in order]
    sorted_colors = [face_colors[i] for i in order]

    # Subtle matching edge tint defines bevels/teeth cleanly without noisy wireframe clutter
    edge_colors = [(c[0] * 0.72, c[1] * 0.72, c[2] * 0.72, min(1.0, c[3] * 0.45)) for c in sorted_colors]
    coll = PolyCollection(sorted_polys, facecolors=sorted_colors, edgecolors=edge_colors, linewidths=0.25)
    ax.add_collection(coll)

    def proj(pt: tuple[float, float, float]) -> tuple[float, float]:
        v = rot @ np.array(pt, dtype=float)
        return float(v[0]), float(v[1])

    if extra_lines:
        for p_a, p_b, style in extra_lines:
            ua, va = proj(p_a)
            ub, vb = proj(p_b)
            ax.plot([ua, ub], [va, vb], **style)

    all_pts = np.vstack(sorted_polys)
    umin, vmin = all_pts.min(axis=0)
    umax, vmax = all_pts.max(axis=0)
    span_u = max(10.0, umax - umin)
    span_v = max(10.0, vmax - vmin)
    xlim = (umin - pad_frac * span_u - xlim_pad[0], umax + pad_frac * span_u + xlim_pad[1])
    ylim = (vmin - pad_frac * span_v - ylim_pad[0], vmax + pad_frac * span_v + ylim_pad[1])
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")
    return proj, xlim, ylim


def _callout(
    ax: plt.Axes,
    proj: callable,
    target_3d: tuple[float, float, float],
    text_uv: tuple[float, float],
    label: str,
    ha: str = "left",
    color: str = "#1f2937",
    box_fc: str = "#ffffff",
) -> None:
    """Draw a clean leader-line callout pointing to a 3D coordinate."""
    tu, tv = proj(target_3d)
    ax.annotate(
        label,
        xy=(tu, tv),
        xytext=text_uv,
        ha=ha,
        va="center",
        fontsize=8.5,
        fontweight="bold",
        color=color,
        bbox=dict(boxstyle="round,pad=0.32", facecolor=box_fc, edgecolor="#94a3b8", linewidth=0.9, alpha=0.96),
        arrowprops=dict(arrowstyle="-|>", color="#334155", lw=1.1, shrinkA=2, shrinkB=2, connectionstyle="arc3,rad=0.05"),
        zorder=20,
    )


def _wall_color(name: str) -> tuple[float, float, float]:
    return {
        "rail_wall": COLORS["charcoal"],
        "rail_table": COLORS["charcoal"],
        "end_stop_left": COLORS["orange"],
        "end_stop_right": COLORS["orange"],
        "carriage": COLORS["blue"],
        "gib": COLORS["yellow"],
        "pinion_knob": COLORS["orange"],
        "rack_lock": COLORS["red"],
        "lock_thumb_cap": COLORS["red"],
        "pan_tilt": COLORS["green"],
        "camera_cradle": COLORS["green_light"],
    }.get(name, COLORS["teal"])


def render_01_overview() -> Path:
    """Side-by-side overview of Side Wall Mount and Rear Table Clamp Mount."""
    fig, (ax_w, ax_t) = plt.subplots(1, 2, figsize=(16, 7.5), dpi=180)
    fig.patch.set_facecolor("#f8fafc")

    # Left: Side wall mount + 3/4" OSB wall slab + camera + USB box + fasteners
    wall_parts = assembly.get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)
    wall_fast = assembly.get_wall_fastener_solids(slide_x=0.0, locked=True)
    cam_refs = assembly.get_camera_reference_solids(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0)
    osb_slab = (
        cq.Workplane("XY")
        .workplane(offset=-75.0)
        .center(0.0, -0.5 * params.OSB_THICKNESS)
        .rect(310.0, params.OSB_THICKNESS)
        .extrude(150.0)
    )
    items_w = [(wall_parts[k], _wall_color(k), 1.0) for k in wall_parts]
    items_w += [
        (wp, COLORS["tpu"] if "rubber" in k else COLORS["silver"], 1.0)
        for k, wp in wall_fast.items()
    ]
    items_w += [
        (osb_slab, COLORS["osb"], 0.35),
        (cam_refs["uneekor_bracket"], COLORS["silver"], 0.9),
        (cam_refs["camera_body"], COLORS["camera"], 0.92),
        (cam_refs["fisheye_lens"], COLORS["tpu"], 0.95),
        (cam_refs["usb_clearance_box"], COLORS["usb"], 0.25),
    ]
    proj_w, xlim_w, ylim_w = _render_scene(
        ax_w, items_w, azim_deg=215.0, elev_deg=22.0, xlim_pad=(52.0, 52.0), ylim_pad=(28.0, 36.0)
    )
    ax_w.set_title("Side / Face-On Wall Slider (rail_wall: 54T / 254.5 mm)", fontsize=12, fontweight="bold", pad=8)
    _callout(ax_w, proj_w, (-120.0, -8.0, 38.0), (xlim_w[1] - 6, ylim_w[1] - 18), "3/4\" (19 mm) OSB Wall\n(~3.6 ft / 1.10 m height)", ha="right")
    _callout(ax_w, proj_w, (-85.0, 12.0, 22.0), (xlim_w[1] - 6, ylim_w[0] + 32), "rail_wall + 4x #8 screws\n(flat-bottom counterbores)", ha="right")
    _callout(ax_w, proj_w, (params.PAWL_X, params.PAWL_SCREW_Y, 58.0), (0.5 * (xlim_w[0] + xlim_w[1]), ylim_w[1] - 16), "M4x80 SHCS + lock_thumb_cap\n(direct slide lock, no pawl)", ha="center")
    _callout(ax_w, proj_w, (params.PAN_PIVOT_X - 24.0, 125.0, 8.0), (xlim_w[0] + 6, ylim_w[1] - 22), "Swing Optix + 2.5 mm Fisheye\n(90 deg left portrait roll)", ha="left")
    _callout(ax_w, proj_w, (params.PAN_PIVOT_X - 24.0, 65.0, 8.0), (xlim_w[0] + 6, ylim_w[0] + 45), ">= 50 mm Open Rear USB Space\n(Micro-USB 3.0 + LED clear)", ha="left")
    _callout(ax_w, proj_w, (params.PINION_X, 34.0, -5.0), (0.5 * (xlim_w[0] + xlim_w[1]), ylim_w[0] + 12), "pinion_knob (18T) + flipped Teks 5/8\"\nwasher (84.8 mm / turn)", ha="center")

    # Right: Rear table mount (default -140 mm drop-down) + 2" tabletop slab + telephoto camera + fasteners
    t_parts = assembly.get_table_mounted_parts(slide_x=0.0, table_thickness=2.0 * params.IN, rail_height=params.TABLE_RISER_DEFAULT_Z)
    t_fast = assembly.get_table_fastener_solids(slide_x=0.0, rail_height=params.TABLE_RISER_DEFAULT_Z, locked=True)
    t_refs = assembly.get_table_reference_solids(slide_x=0.0, table_thickness=2.0 * params.IN, rail_height=params.TABLE_RISER_DEFAULT_Z)
    items_t = []
    for k, wp in t_parts.items():
        if "clamp_pad" in k:
            col = COLORS["tpu"]
        elif "clamp_swivel" in k:
            col = COLORS["silver"]
        elif "clamp_knob" in k:
            col = COLORS["orange"]
        elif "table_clamp" in k:
            col = COLORS["clamp"]
        elif "riser" in k:
            col = COLORS["teal"]
        else:
            col = _wall_color(k)
        items_t.append((wp, col, 1.0))
    items_t += [
        (wp, COLORS["tpu"] if "rubber" in k else COLORS["silver"], 1.0)
        for k, wp in t_fast.items()
    ]

    items_t += [
        (t_refs["tabletop"], COLORS["wood"], 0.28),
        (t_refs["uneekor_bracket"], COLORS["silver"], 0.9),
        (t_refs["camera_body"], COLORS["camera"], 0.92),
        (t_refs["telephoto_lens"], COLORS["tpu"], 0.95),
        (t_refs["usb_clearance_box"], COLORS["usb"], 0.25),
    ]
    proj_t, xlim_t, ylim_t = _render_scene(
        ax_t, items_t, azim_deg=-38.0, elev_deg=20.0, xlim_pad=(55.0, 55.0), ylim_pad=(25.0, 25.0)
    )
    ax_t.set_title("Rear / DTL Table Clamp Slider (rail_table: 62T / 292.2 mm)", fontsize=12, fontweight="bold", pad=8)
    _callout(ax_t, proj_t, (-params.RISER_OUTER_X, -20.0, 10.0), (xlim_t[0] + 8, ylim_t[1] - 18), "2x C-Clamps (10-55 mm jaw)\n+ M8 knob & captive-nut swivel foot")
    _callout(ax_t, proj_t, (params.RISER_OUTER_X, 30.0, -35.0), (xlim_t[1] - 8, ylim_t[1] - 20), "2x Reversible 270 mm Risers\n(-245..+185 mm height range)", ha="right")
    _callout(ax_t, proj_t, (-60.0, -120.0, -25.0), (xlim_t[0] + 8, ylim_t[0] + 22), "Tabletop (10-55 mm / 1/2\"-2\"+)")
    _callout(ax_t, proj_t, (params.PAN_PIVOT_X - 24.0, 185.0, params.TABLE_RISER_DEFAULT_Z + 8.0), (xlim_t[1] - 8, ylim_t[0] + 45), "Telephoto Zoom Camera\n(360 deg ring finger clearance)", ha="right")
    _callout(ax_t, proj_t, (-90.0, params.RISER_RAIL_BACK_Y + 8.0, params.TABLE_RISER_DEFAULT_Z - 20.0), (xlim_t[0] + 100, ylim_t[0] + 16), "rail_table bolted to riser heads\n(4x M4x10 button-head screws)", ha="center")

    fig.suptitle("Uneekor Swing Optix Custom Slider Mounts — Complete System Overview", fontsize=14, fontweight="bold")
    fig.tight_layout()
    out = DOCS_IMG_DIR / "01_overview_both_mounts.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_02_carriage_exploded() -> Path:
    """Exploded isometric diagram of shared slider mechanism + fastener hardware."""
    fig, ax = plt.subplots(figsize=(13.5, 8.2), dpi=180)
    fig.patch.set_facecolor("#f8fafc")

    parts = assembly.get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)

    # Exploded offsets in mounted wall coordinates (X along rail, Y forward, Z up)
    dx_es = 34.0
    dy_car = 34.0
    dz_gib = -30.0
    dy_pin = 54.0
    dz_cap = 26.0

    # Fastener visual solids (M3 end-stop/pinion screws, flipped Teks 5/8" washer, M4x80 slide-lock screw)
    m3_es_screw = cq.Workplane("YZ").circle(1.6).extrude(10.0)
    teks_steel = (
        cq.Workplane("XY")
        .circle(0.5 * params.TEKS_WASHER_OD)
        .circle(0.5 * params.TEKS_WASHER_ID)
        .extrude(params.TEKS_WASHER_STEEL_T)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), -90.0)
    )
    teks_rubber = (
        cq.Workplane("XY")
        .circle(0.5 * params.TEKS_WASHER_OD)
        .circle(0.5 * params.TEKS_WASHER_ID)
        .extrude(params.TEKS_WASHER_RUBBER_T)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), -90.0)
    )
    m3_pin_screw = cq.Workplane("XZ").circle(1.6).extrude(-10.0)
    m4_80_screw = cq.Workplane("XY").circle(2.0).extrude(-params.SLIDE_LOCK_SCREW_LEN)
    m4_80_head = cq.Workplane("XY").circle(3.5).extrude(4.0)

    pin_z_ret = params.PINION_CENTER_Z + params.PINION_RETAIN_R
    z_m4_head_bot = params.SLIDE_LOCK_POCKET_FLOOR_Z + params.SLIDE_LOCK_SCREW_LEN + dz_cap

    items = [
        (parts["rail_wall"], COLORS["charcoal"], 1.0),
        (parts["end_stop_left"].translate((-dx_es, 0.0, 0.0)), COLORS["orange"], 1.0),
        (parts["end_stop_right"].translate((dx_es, 0.0, 0.0)), COLORS["orange"], 1.0),
        (parts["carriage"].translate((0.0, dy_car, 0.0)), COLORS["blue"], 1.0),
        (parts["gib"].translate((0.0, dy_car, dz_gib)), COLORS["yellow"], 1.0),
        (parts["pinion_knob"].translate((0.0, dy_car + dy_pin, 0.0)), COLORS["orange"], 1.0),
        (parts["lock_thumb_cap"].translate((0.0, dy_car, dz_cap)), COLORS["red"], 1.0),
        # Hardware representations
        (teks_steel.translate((params.PINION_X, dy_car + dy_pin + 26.0, pin_z_ret + params.PINION_TEKS_RADIAL_SHIFT)), COLORS["silver"], 1.0),
        (teks_rubber.translate((params.PINION_X, dy_car + dy_pin + 26.9, pin_z_ret + params.PINION_TEKS_RADIAL_SHIFT)), COLORS["tpu"], 1.0),
        (m3_pin_screw.translate((params.PINION_X, dy_car + dy_pin + 34.0, pin_z_ret)), COLORS["silver"], 1.0),
        (m4_80_screw.translate((params.PAWL_X, dy_car + params.PAWL_SCREW_Y, z_m4_head_bot)), COLORS["silver"], 1.0),
        (m4_80_head.translate((params.PAWL_X, dy_car + params.PAWL_SCREW_Y, z_m4_head_bot)), COLORS["silver"], 1.0),
    ]
    # 3 x M3 gib preload screws under gib
    for gx in (-24.0, 0.0, 24.0):
        s_gib = cq.Workplane("XY").circle(1.6).extrude(10.0).translate((gx, dy_car + 8.0, params.CARRIAGE_BOT_Z + dz_gib - 14.0))
        items.append((s_gib, COLORS["silver"], 1.0))
    # End-stop M3x10 screws
    for sx in (-1.0, 1.0):
        for sz in (-params.END_STOP_SCREW_Z, params.END_STOP_SCREW_Z):
            es_x = sx * (0.5 * params.WALL_RAIL_LEN + dx_es + 10.0) - (10.0 if sx < 0 else 0.0)
            items.append((m3_es_screw.translate((es_x, params.END_STOP_SCREW_Y, sz)), COLORS["silver"], 1.0))

    line_style = {"color": "#64748b", "linestyle": "--", "linewidth": 1.0, "alpha": 0.75}
    half_r = 0.5 * params.WALL_RAIL_LEN
    extra_lines = [
        ((-half_r, 8.0, 0.0), (-half_r - dx_es - 15.0, 8.0, 0.0), line_style),
        ((half_r, 8.0, 0.0), (half_r + dx_es + 15.0, 8.0, 0.0), line_style),
        ((params.PINION_X, 16.0, params.PINION_CENTER_Z), (params.PINION_X, dy_car + dy_pin + 34.0, params.PINION_CENTER_Z), line_style),
        ((params.PAWL_X, dy_car + params.PAWL_SCREW_Y, -20.0), (params.PAWL_X, dy_car + params.PAWL_SCREW_Y, z_m4_head_bot + 10.0), line_style),
        ((0.0, dy_car + 8.0, -34.0), (0.0, dy_car + 8.0, params.CARRIAGE_BOT_Z + dz_gib - 14.0), line_style),
    ]

    proj, xlim, ylim = _render_scene(
        ax, items, azim_deg=146.0, elev_deg=22.0, xlim_pad=(52.0, 52.0), ylim_pad=(24.0, 28.0), extra_lines=extra_lines
    )
    ax.set_title("Shared Slider Carriage — Exploded Assembly & Fasteners (Build 2x)", fontsize=13, fontweight="bold", pad=10)

    _callout(ax, proj, (half_r + dx_es + 4.0, 10.5, 25.5), (xlim[0] + 6, ylim[1] - 20), "Right end_stop + 2x M3x10 SHCS\n(plus USB cable tie slot)")
    _callout(ax, proj, (70.0, 12.0, 22.0), (xlim[0] + 6, ylim[1] - 64), "rail_wall / rail_table\n(Module 1.5, 20 deg involute rack)")
    _callout(ax, proj, (25.0, dy_car + 18.0, 28.0), (xlim[0] + 6, ylim[0] + 62), "carriage (4x M3 + 3x M4 inserts)")
    _callout(ax, proj, (0.0, dy_car + 8.0, -35.0 + dz_gib), (xlim[0] + 8, ylim[0] + 16), "gib + 3x M3x10 preload screws\n(adjust evenly for zero play)")
    _callout(ax, proj, (params.PINION_X, dy_car + dy_pin + 28.0, pin_z_ret), (xlim[1] - 125, ylim[0] + 18), "pinion_knob (18T) + M3x10 SHCS +\nflipped Teks 5/8\" bonded washer\n(steel side toward pinion rim)", ha="center")
    _callout(ax, proj, (-half_r - dx_es - 4.0, 10.5, -25.5), (xlim[1] - 6, ylim[0] + 54), "Left end_stop + 2x M3x10 SHCS\n(M3 inserts in rail ends)", ha="right")
    _callout(ax, proj, (params.PAWL_X, dy_car + params.PAWL_SCREW_Y, z_m4_head_bot - 42.0), (xlim[1] - 6, ylim[1] - 60), "M4x80 fully-threaded SHCS\n(threads down 58 mm to -20 mm\ncarriage pocket floor — no pawl)", ha="right")
    _callout(ax, proj, (params.PAWL_X, dy_car + params.PAWL_SCREW_Y, z_m4_head_bot + 2.0), (xlim[1] - 6, ylim[1] - 18), "lock_thumb_cap (shank-first on M4x80)\nthreads into top M4 carriage bridge insert", ha="right")

    fig.tight_layout()
    out = DOCS_IMG_DIR / "02_carriage_exploded.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_03a_phase3_pan_tilt_stage() -> Path:
    """Phase 3: 2-panel diagram for pan_tilt L-knuckle & empty camera_cradle assembly (before camera)."""
    fig, (ax_exp, ax_asm) = plt.subplots(1, 2, figsize=(15.6, 6.8), dpi=180)
    fig.patch.set_facecolor("#f8fafc")

    parts = assembly.get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)
    wall_fast = assembly.get_wall_fastener_solids(slide_x=0.0, locked=True)
    fast_items = [(wp, COLORS["tpu"] if "rubber" in k else COLORS["silver"], 1.0) for k, wp in wall_fast.items()]
    line_style = {"color": "#b45309", "linestyle": "--", "linewidth": 1.3, "alpha": 0.85}

    # --- Panel 1: Exploded mechanical stack (carriage shelf -> pan_tilt -> camera_cradle on -X side of cheek) ---
    dz_pt = 28.0
    dx_cr = -22.0
    items_exp = [
        (parts["carriage"], COLORS["blue"], 1.0),
        (parts["pinion_knob"], COLORS["orange"], 1.0),
        (parts["lock_thumb_cap"], COLORS["red"], 1.0),
        (parts["pan_tilt"].translate((0.0, 0.0, dz_pt)), COLORS["green"], 1.0),
        (parts["camera_cradle"].translate((dx_cr, 0.0, dz_pt)), COLORS["green_light"], 1.0),
    ] + fast_items

    # Visual M4x12 screws & washers along dashed insertion lines
    m4_v = cq.Workplane("XY").circle(2.2).extrude(-12.0)
    w_v = cq.Workplane("XY").circle(4.7).extrude(1.0)
    m4_h = cq.Workplane("YZ").circle(2.2).extrude(12.0)
    w_h = cq.Workplane("YZ").circle(4.7).extrude(1.0)

    z_pan_screw = params.PAN_SHELF_TOP_Z + dz_pt + 22.0
    for py in (params.PAN_PIVOT_Y, params.PAN_PIVOT_Y + params.PAN_ARC_R):
        items_exp.append((m4_v.translate((params.PAN_PIVOT_X, py, z_pan_screw)), COLORS["silver"], 1.0))
        items_exp.append((w_v.translate((params.PAN_PIVOT_X, py, z_pan_screw - 1.0)), COLORS["silver"], 1.0))

    x_tilt_screw = params.PAN_PIVOT_X + params.CRADLE_INNER_DX + dx_cr - 22.0
    y_tilt = params.PAN_PIVOT_Y + params.TILT_PIVOT_DY
    for tz in (params.TILT_PIVOT_Z + dz_pt, params.TILT_PIVOT_Z - params.TILT_ARC_R + dz_pt):
        items_exp.append((m4_h.translate((x_tilt_screw, y_tilt, tz)), COLORS["silver"], 1.0))
        items_exp.append((w_h.translate((x_tilt_screw + 1.0, y_tilt, tz)), COLORS["silver"], 1.0))

    lines_exp = [
        ((params.PAN_PIVOT_X, params.PAN_PIVOT_Y, params.PAN_SHELF_TOP_Z), (params.PAN_PIVOT_X, params.PAN_PIVOT_Y, z_pan_screw), line_style),
        ((params.PAN_PIVOT_X, params.PAN_PIVOT_Y + params.PAN_ARC_R, params.PAN_SHELF_TOP_Z), (params.PAN_PIVOT_X, params.PAN_PIVOT_Y + params.PAN_ARC_R, z_pan_screw), line_style),
        ((x_tilt_screw, y_tilt, params.TILT_PIVOT_Z + dz_pt), (params.PAN_PIVOT_X + params.PT_CHEEK_INNER_DX + 6.0, y_tilt, params.TILT_PIVOT_Z + dz_pt), line_style),
        ((x_tilt_screw, y_tilt, params.TILT_PIVOT_Z - params.TILT_ARC_R + dz_pt), (params.PAN_PIVOT_X + params.PT_CHEEK_INNER_DX + 6.0, y_tilt, params.TILT_PIVOT_Z - params.TILT_ARC_R + dz_pt), line_style),
    ]

    proj_e, xlim_e, ylim_e = _render_scene(
        ax_exp, items_exp, azim_deg=136.0, elev_deg=22.0, xlim_pad=(48.0, 48.0), ylim_pad=(24.0, 28.0), extra_lines=lines_exp
    )
    ax_exp.set_title("Step 1–2: Exploded Pan/Tilt + Cradle Stack (Before Camera)", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_exp, proj_e, (params.PAN_PIVOT_X, params.PAN_PIVOT_Y + 9.0, z_pan_screw), (xlim_e[1] - 4, ylim_e[1] - 12), "1. Bolt pan_tilt onto pan shelf\n2x M4x12 SHCS + washers (pan +/-15°)", ha="right")
    _callout(ax_exp, proj_e, (x_tilt_screw, y_tilt, params.TILT_PIVOT_Z + dz_pt), (xlim_e[0] + 4, ylim_e[1] - 14), "2. Bolt camera_cradle to -X cheek face\n2x M4x12 SHCS + washers enter along +X\ninto Kadrick M4x8 inserts")
    _callout(ax_exp, proj_e, (params.PAN_PIVOT_X + params.CRADLE_INNER_DX + dx_cr, y_tilt + 39.0, params.TILT_PIVOT_Z + dz_pt - 3.5), (xlim_e[0] + 4, ylim_e[0] + 18), "Register lips face INWARD (-X)\nZip-tie neck slot sits at bottom")

    # --- Panel 2: Assembled Empty Cradle Viewed from Front-Left (-X, +Y looking inward) ---
    items_asm = [
        (parts["carriage"], COLORS["blue"], 1.0),
        (parts["pinion_knob"], COLORS["orange"], 1.0),
        (parts["lock_thumb_cap"], COLORS["red"], 1.0),
        (parts["pan_tilt"], COLORS["green"], 1.0),
        (parts["camera_cradle"], COLORS["green_light"], 1.0),
    ] + fast_items
    proj_a, xlim_a, ylim_a = _render_scene(
        ax_asm, items_asm, azim_deg=138.0, elev_deg=18.0, xlim_pad=(48.0, 48.0), ylim_pad=(24.0, 26.0)
    )
    _target_ring(
        ax_asm,
        proj_a,
        (params.PAN_PIVOT_X + params.CRADLE_INNER_DX, params.PAN_PIVOT_Y + params.TILT_PIVOT_DY + params.CAM_BOLT_DY_FROM_TILT, params.TILT_PIVOT_Z + params.CAM_BOLT_DZ_FROM_TILT),
        radius_mm=5.2,
    )
    ax_asm.set_title("Assembled Empty Cradle: Check Clearances Before Mounting Camera", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_asm, proj_a, (params.PAN_PIVOT_X + params.CRADLE_INNER_DX, params.PAN_PIVOT_Y + params.TILT_PIVOT_DY + params.CAM_BOLT_DY_FROM_TILT, params.TILT_PIVOT_Z + params.CAM_BOLT_DZ_FROM_TILT), (xlim_a[0] + 4, ylim_a[1] - 12), "Empty camera seat (+X side)\n29.6 mm gap between top & bottom walls\nØ 6.8 mm hole ready for 1/4\"-20 bolt")
    _callout(ax_asm, proj_a, (params.PAN_PIVOT_X, params.PAN_PIVOT_Y + 24.0, params.PAN_SHELF_TOP_Z + 5.0), (xlim_a[1] - 4, ylim_a[0] + 18), "0 deg index tick on pan flange\nLeave M4 screws lightly snug for aiming", ha="right")
    _callout(ax_asm, proj_a, (params.PAN_PIVOT_X, 62.0, 4.0), (xlim_a[1] - 4, ylim_a[1] - 14), ">= 50 mm open space behind cradle\n(clears pinion_knob & slide lock)", ha="right")

    fig.suptitle("Phase 3 — 2-Axis Pan/Tilt Knuckle & Cradle Mechanics (Build 2x)", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.92])
    out = DOCS_IMG_DIR / "03a_phase3_pan_tilt_stage.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_03b_phase4_camera_cradle_mount() -> Path:
    """Phase 4A: 3-panel close-up showing exact 90 deg left roll & 1/4\"-20 camera mounting."""
    fig, (ax_exp, ax_front, ax_outer) = plt.subplots(1, 3, figsize=(16.5, 6.4), dpi=180)
    fig.patch.set_facecolor("#f8fafc")

    parts = assembly.get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)
    cam_refs = assembly.get_camera_reference_solids(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0)
    arrow_style = {"color": "#b45309", "linestyle": "-", "linewidth": 1.6, "alpha": 0.92}

    pt = parts["pan_tilt"]
    cradle = parts["camera_cradle"]
    bracket = cam_refs["uneekor_bracket"]
    cam_body = cam_refs["camera_body"]
    lens = cam_refs["fisheye_lens"]

    bolt_x_seated = params.PAN_PIVOT_X + params.CRADLE_INNER_DX + params.CRADLE_WALL_THICK + 1.5
    bolt_y = params.PAN_PIVOT_Y + params.TILT_PIVOT_DY + params.CAM_BOLT_DY_FROM_TILT
    bolt_z = params.TILT_PIVOT_Z + params.CAM_BOLT_DZ_FROM_TILT
    bolt_head = cq.Workplane("YZ").circle(4.5).extrude(3.0).translate((bolt_x_seated - 1.5, bolt_y, bolt_z))
    bolt_shank = cq.Workplane("YZ").circle(3.175).extrude(-9.5).translate((bolt_x_seated - 1.5, bolt_y, bolt_z))

    # --- Panel 1: Exploded Slide-In (Camera + Bracket slide +X into Cradle, 1/4"-20 Bolt enters -X) ---
    dx_cam = -38.0
    dx_brk = -18.0
    dx_bolt = 20.0
    items_1 = [
        (pt, COLORS["green"], 1.0),
        (cradle, COLORS["green_light"], 1.0),
        (bracket.translate((dx_brk, 0.0, 0.0)), COLORS["silver"], 0.96),
        (cam_body.translate((dx_cam, 0.0, 0.0)), COLORS["camera"], 0.88),
        (lens.translate((dx_cam, 0.0, 0.0)), COLORS["tpu"], 0.42),
        (bolt_head.translate((dx_bolt, 0.0, 0.0)), COLORS["brass"], 1.0),
        (bolt_shank.translate((dx_bolt, 0.0, 0.0)), COLORS["brass"], 1.0),
    ]
    lines_1 = [
        ((bolt_x_seated + dx_cam - 12.0, bolt_y, bolt_z), (bolt_x_seated - 6.0, bolt_y, bolt_z), arrow_style),
        ((bolt_x_seated + dx_bolt + 4.0, bolt_y, bolt_z), (bolt_x_seated - 1.0, bolt_y, bolt_z), arrow_style),
    ]
    proj_1, xlim_1, ylim_1 = _render_scene(
        ax_exp, items_1, azim_deg=136.0, elev_deg=20.0, xlim_pad=(32.0, 32.0), ylim_pad=(24.0, 26.0), extra_lines=lines_1
    )
    ax_exp.set_title("1. Slide Camera + Bracket (+X) & Bolt (-X)", fontsize=10.5, fontweight="bold", pad=8)
    _callout(ax_exp, proj_1, (bolt_x_seated + dx_cam - 15.0, bolt_y + 10.0, bolt_z + 12.0), (xlim_1[1] - 2, ylim_1[1] - 10), "Swing Optix cube (29x29 mm)\nBracket on camera's RIGHT (+X) side", ha="right")
    _callout(ax_exp, proj_1, (bolt_x_seated + dx_brk - 8.0, bolt_y, bolt_z), (xlim_1[1] - 2, ylim_1[0] + 10), "Uneekor 1/4\"-20 brass bracket\nseats flat inside 29.6 mm rails", ha="right")
    _callout(ax_exp, proj_1, (bolt_x_seated + dx_bolt, bolt_y, bolt_z), (xlim_1[0] + 2, ylim_1[1] - 10), "1/4\"-20 x 3/8\" (9.5 mm) bolt\nenters from outside (+X cheek)")

    # --- Panel 2: Direct Front View Looking Straight Into Lens (Verifying 90 deg Left Roll) ---
    items_2 = [
        (pt, COLORS["green"], 1.0),
        (cradle, COLORS["green_light"], 1.0),
        (bracket, COLORS["silver"], 0.96),
        (cam_body, COLORS["camera"], 0.90),
        (lens, COLORS["tpu"], 0.45),
        (bolt_head, COLORS["brass"], 1.0),
    ]
    proj_2, xlim_2, ylim_2 = _render_scene(
        ax_front, items_2, azim_deg=180.0, elev_deg=0.0, xlim_pad=(24.0, 26.0), ylim_pad=(22.0, 24.0)
    )
    cam_cx = params.PAN_PIVOT_X + params.CRADLE_INNER_DX - params.CAM_BRACKET_T - 0.5 * params.CAM_BODY_W
    # Standing in front facing the lens: -X_wall (camera's top after 90 deg LEFT roll) is screen-RIGHT!
    uc, vc = proj_2((cam_cx, bolt_y + 15.0, bolt_z))
    ax_front.annotate(
        "",
        xy=(uc + 13.0, vc - 1.0),
        xytext=(uc - 1.0, vc + 13.0),
        arrowprops=dict(arrowstyle="-|>", color="#f59e0b", lw=2.4, connectionstyle="arc3,rad=-0.45"),
        zorder=18,
    )
    ax_front.set_title("2. Front Lens View: Verify 90 deg Left Roll", fontsize=10.5, fontweight="bold", pad=8)
    _callout(ax_front, proj_2, (params.PAN_PIVOT_X + params.CRADLE_INNER_DX - 2.0, bolt_y - 4.0, bolt_z + 16.4), (xlim_2[1] - 2, ylim_2[1] - 10), "Upper & lower anti-twist walls\nlock 29x29 cube square (+/-0.3 mm)", ha="right")
    _callout(ax_front, proj_2, (bolt_x_seated, bolt_y, bolt_z), (xlim_2[0] + 2, ylim_2[0] + 10), "1/4\"-20 bolt through 5.5 mm plate\n(~4.0 mm bite into bracket, safe margin)")
    _callout(ax_front, proj_2, (cam_cx - 14.0, bolt_y + 10.0, bolt_z), (xlim_2[1] - 2, ylim_2[0] + 10), "Camera top points -X (90 deg LEFT\nfrom behind; bracket sits on +X wall)", ha="right")

    # --- Panel 3: Direct Outer +X Cheek View (Fastener Map on Outside Plate) ---
    items_3 = [
        (pt, COLORS["green"], 1.0),
        (cradle, COLORS["green_light"], 1.0),
        (bracket, COLORS["silver"], 0.92),
        (cam_body, COLORS["camera"], 0.90),
        (bolt_head, COLORS["brass"], 1.0),
    ]
    proj_3, xlim_3, ylim_3 = _render_scene(
        ax_outer, items_3, azim_deg=270.0, elev_deg=0.0, xlim_pad=(24.0, 24.0), ylim_pad=(20.0, 24.0)
    )
    outer_x = params.PAN_PIVOT_X + params.CRADLE_INNER_DX + params.CRADLE_WALL_THICK
    tilt_y_piv = params.PAN_PIVOT_Y + params.TILT_PIVOT_DY
    _target_ring(ax_outer, proj_3, (outer_x, bolt_y, bolt_z), radius_mm=5.4, color="#f59e0b")
    _target_ring(ax_outer, proj_3, (outer_x, tilt_y_piv + 16.0, params.TILT_PIVOT_Z - 17.5), radius_mm=4.2, color="#10b981")

    ax_outer.set_title("3. Direct Outer +X View (Bolt & Tie Access)", fontsize=10.5, fontweight="bold", pad=8)
    _callout(ax_outer, proj_3, (params.PAN_PIVOT_X + params.PT_CHEEK_OUTER_DX, tilt_y_piv, params.TILT_PIVOT_Z - 4.0), (xlim_3[0] + 2, ylim_3[1] - 10), "pan_tilt 10 mm outer cheek\n(holds 2x Kadrick M4x8;\ntilt screws enter from -X)")
    _callout(ax_outer, proj_3, (outer_x, bolt_y, bolt_z), (xlim_3[1] - 2, ylim_3[1] - 12), "1/4\"-20 x 3/8\" Bolt\n(Ø 6.8 mm open hole)", ha="right")
    _callout(ax_outer, proj_3, (outer_x, tilt_y_piv + 16.0, params.TILT_PIVOT_Z - 17.5), (xlim_3[1] - 2, ylim_3[0] + 10), "USB Zip-Tie Slot\n(5.5 x 2.6 mm)", ha="right")

    fig.suptitle("Phase 4A — Direct 1/4\"-20 Camera Mounting & 90° Left Portrait Roll", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.92])
    out = DOCS_IMG_DIR / "03b_phase4_camera_cradle_mount.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_03c_phase4_lenses_and_cabling() -> Path:
    """Phase 4B: Side vs Rear lens clearances + 52 mm rear USB corridor & 3-point zip-tie cable path."""
    fig = plt.figure(figsize=(16.0, 8.0), dpi=180)
    fig.patch.set_facecolor("#f8fafc")
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1.45], wspace=0.14, hspace=0.26)
    ax_fish = fig.add_subplot(gs[0, 0])
    ax_tele = fig.add_subplot(gs[1, 0])
    ax_usb = fig.add_subplot(gs[:, 1])

    parts = assembly.get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)
    wall_fast = assembly.get_wall_fastener_solids(slide_x=0.0, locked=True)
    cam_refs = assembly.get_camera_reference_solids(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0)

    head_keys = ["carriage", "pinion_knob", "lock_thumb_cap", "pan_tilt", "camera_cradle"]
    fast_items = [(wp, COLORS["tpu"] if "rubber" in k else COLORS["silver"], 1.0) for k, wp in wall_fast.items()]
    base_head = [(parts[k], _wall_color(k), 1.0) for k in head_keys] + fast_items
    cam_cx = params.PAN_PIVOT_X + params.CRADLE_INNER_DX - params.CAM_BRACKET_T - 0.5 * params.CAM_BODY_W
    y_cam_cy = params.PAN_PIVOT_Y + params.TILT_PIVOT_DY + params.CAM_BOLT_DY_FROM_TILT
    y_cam_front = y_cam_cy + 0.5 * params.CAM_BODY_L
    z_cam_cz = params.TILT_PIVOT_Z + params.CAM_BOLT_DZ_FROM_TILT

    # --- Top-Left: Top-Down Side 2.5 mm Fisheye FOV Check ---
    y_fish_face = y_cam_front + params.FISHEYE_L
    ray_style = {"color": "#f59e0b", "linestyle": "--", "linewidth": 1.8, "alpha": 0.95}
    dx_ray = 70.0 * math.tan(math.radians(82.0))
    dy_ray = 70.0
    fov_lines = [
        ((cam_cx, y_fish_face, z_cam_cz), (cam_cx - 48.0, y_fish_face + 48.0 / math.tan(math.radians(82.5)), z_cam_cz), ray_style),
        ((cam_cx, y_fish_face, z_cam_cz), (cam_cx + 48.0, y_fish_face + 48.0 / math.tan(math.radians(82.5)), z_cam_cz), ray_style),
    ]
    items_fish = base_head + [
        (cam_refs["uneekor_bracket"], COLORS["silver"], 0.9),
        (cam_refs["camera_body"], COLORS["camera"], 0.92),
        (cam_refs["fisheye_lens"], COLORS["tpu"], 0.96),
    ]
    proj_f, xlim_f, ylim_f = _render_scene(
        ax_fish, items_fish, azim_deg=0.0, elev_deg=-89.9, xlim_pad=(48.0, 48.0), ylim_pad=(16.0, 26.0), extra_lines=fov_lines
    )
    ax_fish.set_title("Side Mount: 2.5 mm Fisheye (~165° FOV) Clear of 6 mm Setback", fontsize=10.2, fontweight="bold", pad=10)
    _callout(ax_fish, proj_f, (cam_cx + 35.0, y_fish_face + 4.5, z_cam_cz), (xlim_f[1] - 2, ylim_f[1] - 14), "85° half-angle FOV rays\nZero cradle inside cone", ha="right")
    _callout(ax_fish, proj_f, (params.PAN_PIVOT_X + params.CRADLE_INNER_DX, y_cam_front - 6.0, z_cam_cz), (xlim_f[1] - 2, ylim_f[0] + 20), "6 mm cradle setback\nstays well behind lens", ha="right")

    # --- Bottom-Left: Top-Down Rear 3.1–8.6 mm Telephoto Zoom Ring Check ---
    items_tele = base_head + [
        (cam_refs["uneekor_bracket"], COLORS["silver"], 0.9),
        (cam_refs["camera_body"], COLORS["camera"], 0.92),
        (cam_refs["telephoto_lens"], COLORS["tpu"], 0.96),
        (cam_refs["telephoto_ring_clear"], COLORS["fov"], 0.25),
    ]
    proj_t, xlim_t, ylim_t = _render_scene(
        ax_tele, items_tele, azim_deg=0.0, elev_deg=-89.9, xlim_pad=(48.0, 48.0), ylim_pad=(16.0, 26.0)
    )
    ax_tele.set_title("Rear Mount: 3.1–8.6 mm Telephoto (360° Thumbscrew Access)", fontsize=10.2, fontweight="bold", pad=10)
    _callout(ax_tele, proj_t, (cam_cx - 24.0, y_cam_front + 28.0, z_cam_cz), (xlim_t[0] + 2, ylim_t[1] - 18), "50 mm zoom barrel + 8 mm screws\n360° clear finger access")
    _callout(ax_tele, proj_t, (cam_cx + 22.0, y_cam_front + 18.0, z_cam_cz), (xlim_t[1] - 2, ylim_t[0] + 20), "Cradle stops behind\nfocus/aperture/zoom rings", ha="right")

    # --- Right Panel: 52 mm Rear USB Corridor & 3-Point Zip-Tie Strain Relief ---
    cable_style = {"color": "#0284c7", "linestyle": "-", "linewidth": 3.2, "alpha": 0.95}
    y_cam_rear = y_cam_cy - 0.5 * params.CAM_BODY_L  # 88.0 mm
    p_usb_plug = (cam_cx, y_cam_rear, z_cam_cz)
    p_usb_exit = (cam_cx, y_cam_rear - 18.0, z_cam_cz - 10.0)
    p_slot_1 = (params.PAN_PIVOT_X + 13.75, params.PAN_PIVOT_Y + params.TILT_PIVOT_DY + 16.0, params.TILT_PIVOT_Z - 17.5)
    p_loop_mid = (0.0, 44.0, -34.0)
    p_slot_2 = (-24.0, 21.0, -39.5)
    p_slot_3 = (-0.5 * params.WALL_RAIL_LEN - 3.0, 13.8, 0.0)
    p_to_pc = (-0.5 * params.WALL_RAIL_LEN - 26.0, 14.0, -28.0)

    cable_pts = [p_usb_plug, p_usb_exit, p_slot_1, p_loop_mid, p_slot_2, (-80.0, 20.0, -22.0), p_slot_3, p_to_pc]
    cable_lines = [(cable_pts[i], cable_pts[i + 1], cable_style) for i in range(len(cable_pts) - 1)]

    # Right-angle Micro-USB plug cylinder protruding behind camera rear panel
    usb_plug = (
        cq.Workplane("XZ")
        .center(cam_cx, z_cam_cz)
        .rect(12.0, 9.0)
        .extrude(-14.0)
        .translate((0.0, y_cam_rear, 0.0))
    )
    led_dot = cq.Workplane("XY").circle(1.6).extrude(2.0).translate((cam_cx - 9.0, y_cam_rear - 1.0, z_cam_cz + 10.0))

    items_usb = [(parts[k], _wall_color(k), 1.0) for k in parts] + fast_items + [
        (cam_refs["uneekor_bracket"], COLORS["silver"], 0.9),
        (cam_refs["camera_body"], COLORS["camera"], 0.92),
        (cam_refs["fisheye_lens"], COLORS["tpu"], 0.95),
        (cam_refs["usb_clearance_box"], COLORS["usb"], 0.25),
        (usb_plug, COLORS["tpu"], 1.0),
        (led_dot, COLORS["usb"], 1.0),
    ]
    proj_u, xlim_u, ylim_u = _render_scene(
        ax_usb, items_usb, azim_deg=128.0, elev_deg=22.0, xlim_pad=(48.0, 48.0), ylim_pad=(24.0, 28.0), extra_lines=cable_lines
    )
    for pt_z in (p_slot_1, p_slot_2, p_slot_3):
        _target_ring(ax_usb, proj_u, pt_z, radius_mm=5.0, color="#f59e0b")

    ax_usb.set_title("52 mm Rear USB 3.0 / PWR Corridor & 3-Point Strain Relief", fontsize=11.0, fontweight="bold", pad=8)
    # At azim=128 deg: camera/+X side is screen-LEFT; end_stop_left/-X side is screen-RIGHT -> match box sides!
    _callout(ax_usb, proj_u, p_usb_exit, (xlim_u[0] + 4, ylim_u[1] - 12), "Right-angle Micro-USB 3.0 + 6-pin PWR\n(52 mm clear gap to pinion_knob; LED visible)")
    _callout(ax_usb, proj_u, p_slot_1, (xlim_u[0] + 4, ylim_u[0] + 18), "Zip-tie #1: camera_cradle lower neck\n(anchoring behind cradle moves with tilt)")
    _callout(ax_usb, proj_u, p_loop_mid, (0.50 * (xlim_u[0] + xlim_u[1]), ylim_u[0] + 6), "Leave soft slack service loop\nfor +/-15 deg pan & tilt travel", ha="center")
    _callout(ax_usb, proj_u, p_slot_2, (xlim_u[1] - 4, ylim_u[0] + 22), "Zip-tie #2: carriage lower skirt", ha="right")
    _callout(ax_usb, proj_u, p_slot_3, (xlim_u[1] - 4, ylim_u[1] - 18), "Zip-tie #3: end_stop outer ear -> PC\n(active repeater USB cannot be extended)", ha="right")

    fig.suptitle("Phase 4B — Optical Lens Clearance & Micro-USB 3.0 / PWR Cable Routing", fontsize=13.5, fontweight="bold")
    fig.subplots_adjust(left=0.03, right=0.98, top=0.88, bottom=0.05)
    out = DOCS_IMG_DIR / "03c_phase4_lenses_and_cabling.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def _single_clamp_mode_items(rail_height: float, table_thickness: float = 2.0 * params.IN):
    """Build single-side clamp + riser + tabletop slice + rail section for clear side-iso view."""
    t_parts = assembly.get_table_mounted_parts(slide_x=0.0, table_thickness=table_thickness, rail_height=rail_height)
    t_fast = assembly.get_table_fastener_solids(slide_x=0.0, rail_height=rail_height, locked=True)
    t_refs = assembly.get_table_reference_solids(slide_x=0.0, table_thickness=table_thickness, rail_height=rail_height)

    # Keep all parts except right-side clamp/riser noise if we focus cleanly around left clamp + center camera
    items = []
    for k, wp in t_parts.items():
        if "_right" in k:
            continue
        if "clamp_pad" in k:
            col = COLORS["tpu"]
        elif "clamp_swivel" in k:
            col = COLORS["silver"]
        elif "clamp_knob" in k:
            col = COLORS["orange"]
        elif "table_clamp" in k:
            col = COLORS["clamp"]
        elif "riser" in k:
            col = COLORS["teal"]
        else:
            col = _wall_color(k)
        items.append((wp, col, 1.0))
    for k, wp in t_fast.items():
        if "_right" in k:
            continue
        items.append((wp, COLORS["tpu"] if "rubber" in k else COLORS["silver"], 1.0))

    # M8 screw shaft extending cleanly from knob up to swivel pad
    m8_shaft = (
        cq.Workplane("XY")
        .workplane(offset=-params.CLAMP_JAW_OPENING - params.CLAMP_BOT_JAW_T - 12.0)
        .center(-params.RISER_OUTER_X, params.CLAMP_SCREW_Y)
        .circle(4.0)
        .extrude(params.CLAMP_JAW_OPENING + params.CLAMP_BOT_JAW_T + 12.0 - table_thickness)
    )
    # 2x M4x10 button-head bolts attaching rail_table onto left riser head (+Y_table = RISER_RAIL_BACK_Y)
    bolt_plane = cq.Plane(
        origin=(0.0, params.RISER_RAIL_BACK_Y + 8.0, 0.0),
        xDir=(1.0, 0.0, 0.0),
        normal=(0.0, 1.0, 0.0),
    )
    for rz in (rail_height - 7.0, rail_height + 7.0):
        b = cq.Workplane(bolt_plane).center(-params.RISER_OUTER_X, -rz).circle(2.2).extrude(-14.0)
        items.append((b, COLORS["silver"], 1.0))

    items += [
        (m8_shaft, COLORS["silver"], 1.0),
        (t_refs["tabletop"], COLORS["wood"], 0.30),
        (t_refs["camera_body"], COLORS["camera"], 0.90),
        (t_refs["telephoto_lens"], COLORS["tpu"], 0.92),
    ]
    return items


def render_04_table_clamp_riser_modes() -> Path:
    """Dual panel comparing Drop-Down (tall table > 3.6 ft) and Flip-Up (shorter table) riser modes."""
    fig, (ax_d, ax_u) = plt.subplots(1, 2, figsize=(16, 8.2), dpi=180)
    fig.patch.set_facecolor("#f8fafc")

    # Left: Drop-Down (-140 mm, range -245..-69 mm)
    items_d = _single_clamp_mode_items(rail_height=-140.0, table_thickness=2.0 * params.IN)
    proj_d, xlim_d, ylim_d = _render_scene(
        ax_d, items_d, azim_deg=-68.0, elev_deg=14.0, xlim_pad=(52.0, 52.0), ylim_pad=(25.0, 28.0)
    )
    ax_d.set_title("Tall Table (> 3.6 ft): Drop-Down Mode (-245 to -69 mm)", fontsize=12, fontweight="bold", pad=8)
    _callout(ax_d, proj_d, (-params.RISER_OUTER_X, -20.0, 10.0), (xlim_d[0] + 6, ylim_d[1] - 18), "clamp_pad recessed into top jaw\n(10-55 mm jaw opening)")
    _callout(ax_d, proj_d, (-params.RISER_OUTER_X, params.CLAMP_SCREW_Y, -90.0), (xlim_d[0] + 6, ylim_d[0] + 22), "M8x90 bolt + regular M8 nuts\n+ captive M8-nut swivel foot")
    _callout(ax_d, proj_d, (-params.RISER_OUTER_X, params.CLAMP_SPINE_OUT_Y, -55.0), (xlim_d[1] - 6, ylim_d[0] + 22), "45 deg spine keyway (3x M4 inserts)\n+ 2x M4x25 SHCS + Teks 5/8\" washers", ha="right")
    _callout(ax_d, proj_d, (-params.RISER_OUTER_X, params.RISER_RAIL_BACK_Y + 2.0, -140.0), (xlim_d[0] + 6, ylim_d[0] + 68), "rail_table bolted to stepped riser head\n(M4x10 low-head SHCS <= 2.8 mm, 2x/side)")
    _callout(ax_d, proj_d, (-params.RISER_OUTER_X, 30.0, 75.0), (xlim_d[1] - 6, ylim_d[1] - 22), "Riser tail projects above clamp\n(10 mm scale marks for leveling)", ha="right")

    # Right: Flip-Up (+100 mm, range -8..+185 mm) on thinner 1/2" tabletop
    items_u = _single_clamp_mode_items(rail_height=100.0, table_thickness=0.5 * params.IN)
    proj_u, xlim_u, ylim_u = _render_scene(
        ax_u, items_u, azim_deg=-68.0, elev_deg=14.0, xlim_pad=(52.0, 52.0), ylim_pad=(25.0, 28.0)
    )
    ax_u.set_title("Shorter Table: Flip-Up Mode (Bar Flipped 180°, -8 to +185 mm)", fontsize=12, fontweight="bold", pad=8)
    _callout(ax_u, proj_u, (-params.RISER_OUTER_X, 30.0, 100.0), (xlim_u[1] - 6, ylim_u[1] - 18), "Stepped head flipped UP\n(8.2 mm clear behind rail_table)", ha="right")
    _callout(ax_u, proj_u, (-params.RISER_OUTER_X, params.CLAMP_SPINE_OUT_Y, -18.0), (xlim_u[1] - 6, ylim_u[0] + 80), "Same 2x M4x25 SHCS + Teks 5/8\"\nbonded washers lock bar at any Z", ha="right")
    _callout(ax_u, proj_u, (-params.RISER_OUTER_X, -20.0, -12.7), (xlim_u[0] + 6, ylim_u[1] - 32), "Shown on 1/2\" (12.7 mm) thin table\n(tighten regular M8 lock nut vs jaw)")
    _callout(ax_u, proj_u, (-params.RISER_OUTER_X, params.CLAMP_SCREW_Y, -90.0), (xlim_u[0] + 6, ylim_u[0] + 20), "clamp_knob + M8x90 bolt\nreaches 10..55 mm tables cleanly")

    fig.suptitle("Rear Table Clamp & Reversible 270 mm Height Riser Configurations", fontsize=14, fontweight="bold")
    fig.tight_layout()
    out = DOCS_IMG_DIR / "04_table_clamp_riser_modes.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def _brass_insert(dia: float, depth: float, axis: str = "+Z") -> cq.Workplane:
    """Create a stylized brass heat-set insert solid oriented along axis ('+X','-X','+Y','-Y','+Z','-Z')."""
    cyl = cq.Workplane("XY").circle(0.5 * dia).extrude(depth)
    if axis == "-Z":
        return cyl.rotate((0, 0, 0), (1, 0, 0), 180.0)
    if axis == "+X":
        return cyl.rotate((0, 0, 0), (0, 1, 0), 90.0)
    if axis == "-X":
        return cyl.rotate((0, 0, 0), (0, 1, 0), -90.0)
    if axis == "+Y":
        return cyl.rotate((0, 0, 0), (1, 0, 0), -90.0)
    if axis == "-Y":
        return cyl.rotate((0, 0, 0), (1, 0, 0), 90.0)
    return cyl


def _target_ring(
    ax: plt.Axes,
    proj: callable,
    target_3d: tuple[float, float, float],
    radius_mm: float = 4.2,
    color: str = "#f59e0b",
) -> None:
    """Draw a bright circular reticle around an exact hole center in orthographic face views."""
    from matplotlib.patches import Circle

    tu, tv = proj(target_3d)
    ax.add_patch(
        Circle(
            (tu, tv),
            radius=radius_mm,
            fill=False,
            edgecolor=color,
            linewidth=2.0,
            linestyle="-",
            zorder=16,
        )
    )
    ax.plot([tu - 1.4, tu + 1.4], [tv, tv], color=color, linewidth=1.2, zorder=17)
    ax.plot([tu, tu], [tv - 1.4, tv + 1.4], color=color, linewidth=1.2, zorder=17)


def render_05a_phase1_rail_inserts() -> Path:
    """Phase 1A: rail_wall & rail_table 4x M3 end-stop inserts (3D context + direct -X/+X end faces)."""
    fig = plt.figure(figsize=(15.8, 5.8), dpi=180)
    fig.patch.set_facecolor("#f8fafc")
    gs = fig.add_gridspec(1, 3, width_ratios=[1.85, 1.0, 1.0], wspace=0.12)
    ax_3d = fig.add_subplot(gs[0, 0])
    ax_nx = fig.add_subplot(gs[0, 1])
    ax_px = fig.add_subplot(gs[0, 2])

    parts = assembly.get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)
    rail = parts["rail_wall"]
    half_r = 0.5 * params.WALL_RAIL_LEN
    arrow_style = {"color": "#b45309", "linestyle": "-", "linewidth": 1.6, "alpha": 0.9}

    # Panel 1: 3D context with both ends
    items_3d = [(rail, COLORS["charcoal"], 1.0)]
    lines_3d = []
    for sx, ax_dir in ((-1.0, "+X"), (1.0, "-X")):
        for sz in (-params.END_STOP_SCREW_Z, params.END_STOP_SCREW_Z):
            x_face = sx * half_r
            x_ins = x_face + sx * 16.0
            ins = _brass_insert(params.M3_INSERT_D, params.M3_INSERT_DEPTH, ax_dir).translate(
                (x_ins, params.END_STOP_SCREW_Y, sz)
            )
            items_3d.append((ins, COLORS["brass"], 1.0))
            lines_3d.append(((x_ins + sx * 4.0, params.END_STOP_SCREW_Y, sz), (x_face, params.END_STOP_SCREW_Y, sz), arrow_style))

    proj_3d, xlim_3d, ylim_3d = _render_scene(
        ax_3d, items_3d, azim_deg=212.0, elev_deg=22.0, xlim_pad=(48.0, 48.0), ylim_pad=(24.0, 28.0), extra_lines=lines_3d
    )
    ax_3d.set_title("3D Insertion Direction (rail_wall 54T shown; repeat on rail_table 62T)", fontsize=10.5, fontweight="bold", pad=8)
    _callout(ax_3d, proj_3d, (half_r + 16.0, params.END_STOP_SCREW_Y, params.END_STOP_SCREW_Z), (xlim_3d[0] + 4, ylim_3d[1] - 14), "2x M3 inserts on +X end\n(press straight along -X)")
    _callout(ax_3d, proj_3d, (-half_r - 16.0, params.END_STOP_SCREW_Y, -params.END_STOP_SCREW_Z), (xlim_3d[1] - 4, ylim_3d[0] + 18), "2x M3 inserts on -X end\n(press straight along +X)", ha="right")

    # Panels 2 & 3: Direct end-face views facing straight toward the viewer
    for ax_end, sx, ax_dir, azim, label in (
        (ax_nx, -1.0, "+X", 90.0, "Direct -X End Face (facing viewer)"),
        (ax_px, 1.0, "-X", 270.0, "Direct +X End Face (facing viewer)"),
    ):
        x_face = sx * half_r
        items_f = [(rail, COLORS["charcoal"], 1.0)]
        for sz in (-params.END_STOP_SCREW_Z, params.END_STOP_SCREW_Z):
            # Render brass insert 0.4 mm proud so the viewer sees the exact bronze pocket fill
            x_plug = x_face - sx * (params.M3_INSERT_DEPTH - 0.4)
            ins_f = _brass_insert(params.M3_INSERT_D, params.M3_INSERT_DEPTH, ax_dir).translate(
                (x_plug, params.END_STOP_SCREW_Y, sz)
            )
            items_f.append((ins_f, COLORS["brass"], 1.0))

        proj_f, xlim_f, ylim_f = _render_scene(
            ax_end, items_f, azim_deg=azim, elev_deg=0.0, xlim_pad=(18.0, 22.0), ylim_pad=(16.0, 18.0)
        )
        for sz in (-params.END_STOP_SCREW_Z, params.END_STOP_SCREW_Z):
            _target_ring(ax_end, proj_f, (x_face, params.END_STOP_SCREW_Y, sz), radius_mm=4.2)

        ax_end.set_title(label, fontsize=10.5, fontweight="bold", pad=8)
        _callout(
            ax_end,
            proj_f,
            (x_face, params.END_STOP_SCREW_Y, params.END_STOP_SCREW_Z),
            (xlim_f[1] - 2, ylim_f[1] - 8),
            f"M3 insert #1\nY={params.END_STOP_SCREW_Y:.1f}, Z=+{params.END_STOP_SCREW_Z:.1f} mm",
            ha="right",
        )
        _callout(
            ax_end,
            proj_f,
            (x_face, params.END_STOP_SCREW_Y, -params.END_STOP_SCREW_Z),
            (xlim_f[1] - 2, ylim_f[0] + 8),
            f"M3 insert #2\nY={params.END_STOP_SCREW_Y:.1f}, Z=-{params.END_STOP_SCREW_Z:.1f} mm\n({2.0 * params.END_STOP_SCREW_Z:.1f} mm apart)",
            ha="right",
        )

    fig.suptitle("Phase 1A — Rail End Inserts: 4x M3 per Rail (8x M3 Total Across Both Mounts)", fontsize=13.0, fontweight="bold")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.86, bottom=0.05)
    out = DOCS_IMG_DIR / "05a_phase1_rail_inserts.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_05b_phase1_carriage_inserts() -> Path:
    """Phase 1B: carriage 7 inserts (4x M3 + 3x M4) across 3D context + 3 direct orthogonal face views."""
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.2), dpi=180)
    fig.patch.set_facecolor("#f8fafc")
    ax_3d, ax_top, ax_front, ax_bot = axes[0, 0], axes[0, 1], axes[1, 0], axes[1, 1]

    parts = assembly.get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)
    car = parts["carriage"]
    arrow_style = {"color": "#b45309", "linestyle": "-", "linewidth": 1.6, "alpha": 0.9}

    # --- Panel 1 (Top-Left): 3D Context showing upright + upside-down ---
    car_top = car.translate((0.0, 0.0, 48.0))
    car_bot = car.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0).translate((0.0, 0.0, -52.0))
    items_3d = [(car_top, COLORS["blue"], 1.0), (car_bot, COLORS["blue"], 1.0)]
    lines_3d = []

    pawl_pt = (params.PAWL_X, params.PAWL_SCREW_Y, params.CARRIAGE_TOP_Z + 48.0)
    items_3d.append((_brass_insert(params.M4_INSERT_D, params.M4_INSERT_DEPTH, "-Z").translate((pawl_pt[0], pawl_pt[1], pawl_pt[2] + 14.0)), COLORS["brass"], 1.0))
    lines_3d.append(((pawl_pt[0], pawl_pt[1], pawl_pt[2] + 15.0), pawl_pt, arrow_style))

    for py in (params.PAN_PIVOT_Y, params.PAN_PIVOT_Y + params.PAN_ARC_R):
        spt = (params.PAN_PIVOT_X, py, params.PAN_SHELF_TOP_Z + 48.0)
        items_3d.append((_brass_insert(params.M4_INSERT_D, params.M4_INSERT_DEPTH, "-Z").translate((spt[0], spt[1], spt[2] + 14.0)), COLORS["brass"], 1.0))
        lines_3d.append(((spt[0], spt[1], spt[2] + 15.0), spt, arrow_style))

    boss_pt = (params.PINION_X, params.CARRIAGE_FRONT_Y, params.PINION_CENTER_Z + params.PINION_RETAIN_R + 48.0)
    items_3d.append((_brass_insert(params.M3_INSERT_D, params.M3_INSERT_DEPTH, "-Y").translate((boss_pt[0], boss_pt[1] + 14.0, boss_pt[2])), COLORS["brass"], 1.0))
    lines_3d.append(((boss_pt[0], boss_pt[1] + 15.0, boss_pt[2]), boss_pt, arrow_style))

    for gx in (-24.0, 0.0, 24.0):
        gpt = (gx, -8.0, 44.0 - 52.0)
        items_3d.append((_brass_insert(params.M3_INSERT_D, params.M3_INSERT_DEPTH, "-Z").translate((gpt[0], gpt[1], gpt[2] + 14.0)), COLORS["brass"], 1.0))
        lines_3d.append(((gpt[0], gpt[1], gpt[2] + 15.0), gpt, arrow_style))

    proj_3d, xlim_3d, ylim_3d = _render_scene(
        ax_3d, items_3d, azim_deg=142.0, elev_deg=22.0, xlim_pad=(48.0, 48.0), ylim_pad=(20.0, 22.0), extra_lines=lines_3d
    )
    ax_3d.set_title("3D Context: Upright & Inverted Carriage (All 7 Inserts)", fontsize=10.8, fontweight="bold", pad=8)
    _callout(ax_3d, proj_3d, (pawl_pt[0], pawl_pt[1], pawl_pt[2] + 14.0), (xlim_3d[0] + 4, ylim_3d[1] - 12), "1x M4 Top Slide-Lock Bridge")
    _callout(ax_3d, proj_3d, (boss_pt[0], boss_pt[1] + 14.0, boss_pt[2]), (xlim_3d[1] - 4, ylim_3d[1] - 14), "1x M3 Front Pinion Boss", ha="right")
    _callout(ax_3d, proj_3d, (params.PAN_PIVOT_X, params.PAN_PIVOT_Y + params.PAN_ARC_R, params.PAN_SHELF_TOP_Z + 62.0), (xlim_3d[0] + 4, 0.5 * (ylim_3d[0] + ylim_3d[1]) + 8), "2x M4 Pan Shelf Top")
    _callout(ax_3d, proj_3d, (0.0, -8.0, 6.0), (xlim_3d[1] - 4, ylim_3d[0] + 14), "3x M3 Bottom Gib Jaw", ha="right")

    # --- Panel 2 (Top-Right): Direct Top-Down View (1x M4 Pawl + 2x M4 Pan Shelf) ---
    items_top = [(car, COLORS["blue"], 1.0)]
    pawl_ins_t = _brass_insert(params.M4_INSERT_D, params.M4_INSERT_DEPTH, "-Z").translate(
        (params.PAWL_X, params.PAWL_SCREW_Y, params.CARRIAGE_TOP_Z + 0.4)
    )
    items_top.append((pawl_ins_t, COLORS["brass"], 1.0))
    for py in (params.PAN_PIVOT_Y, params.PAN_PIVOT_Y + params.PAN_ARC_R):
        items_top.append(
            (_brass_insert(params.M4_INSERT_D, params.M4_INSERT_DEPTH, "-Z").translate((params.PAN_PIVOT_X, py, params.PAN_SHELF_TOP_Z + 0.4)), COLORS["brass"], 1.0)
        )
    proj_t, xlim_t, ylim_t = _render_scene(
        ax_top, items_top, azim_deg=0.0, elev_deg=-89.9, xlim_pad=(32.0, 34.0), ylim_pad=(14.0, 14.0)
    )
    _target_ring(ax_top, proj_t, (params.PAWL_X, params.PAWL_SCREW_Y, params.CARRIAGE_TOP_Z), radius_mm=5.0)
    _target_ring(ax_top, proj_t, (params.PAN_PIVOT_X, params.PAN_PIVOT_Y, params.PAN_SHELF_TOP_Z), radius_mm=5.0)
    _target_ring(ax_top, proj_t, (params.PAN_PIVOT_X, params.PAN_PIVOT_Y + params.PAN_ARC_R, params.PAN_SHELF_TOP_Z), radius_mm=5.0)
    ax_top.set_title("Direct Top-Down Face (+Z Facing Viewer): 3x M4 Inserts", fontsize=10.8, fontweight="bold", pad=8)
    _callout(ax_top, proj_t, (params.PAWL_X, params.PAWL_SCREW_Y, params.CARRIAGE_TOP_Z), (xlim_t[1] - 4, ylim_t[0] + 14), f"1x M4: Slide-Lock Screw Bridge\n(Z = +{params.CARRIAGE_TOP_Z:.0f} mm upper boss)")
    _callout(ax_top, proj_t, (params.PAN_PIVOT_X, params.PAN_PIVOT_Y, params.PAN_SHELF_TOP_Z), (xlim_t[0] + 4, ylim_t[1] - 10), f"M4 Pan Pivot (inner)\nY = {params.PAN_PIVOT_Y:.1f} mm")
    _callout(ax_top, proj_t, (params.PAN_PIVOT_X, params.PAN_PIVOT_Y + params.PAN_ARC_R, params.PAN_SHELF_TOP_Z), (xlim_t[1] - 4, ylim_t[1] - 12), f"M4 Pan Lock (outer)\nY = {params.PAN_PIVOT_Y + params.PAN_ARC_R:.1f} mm ({params.PAN_ARC_R:.1f} mm pitch)", ha="right")

    # --- Panel 3 (Bottom-Left): Direct Front View (+Y Facing Viewer) ---
    items_front = [(car, COLORS["blue"], 1.0)]
    boss_z = params.PINION_CENTER_Z + params.PINION_RETAIN_R
    items_front.append(
        (_brass_insert(params.M3_INSERT_D, params.M3_INSERT_DEPTH, "-Y").translate((params.PINION_X, params.CARRIAGE_FRONT_Y + 0.4, boss_z)), COLORS["brass"], 1.0)
    )
    proj_f, xlim_f, ylim_f = _render_scene(
        ax_front, items_front, azim_deg=180.0, elev_deg=0.0, xlim_pad=(28.0, 28.0), ylim_pad=(18.0, 22.0)
    )
    _target_ring(ax_front, proj_f, (params.PINION_X, params.CARRIAGE_FRONT_Y, boss_z), radius_mm=4.6)
    ax_front.set_title("Direct Front Face (+Y Facing Viewer): 1x M3 Pinion Retainer", fontsize=10.8, fontweight="bold", pad=8)
    _callout(ax_front, proj_f, (params.PINION_X, params.CARRIAGE_FRONT_Y, boss_z), (xlim_f[1] - 4, ylim_f[1] - 12), f"1x M3 Pinion Retainer Boss\nCentered {params.PINION_RETAIN_R:.1f} mm above Ø {params.PINION_BORE_D:.0f} mm bore", ha="right")
    _callout(ax_front, proj_f, (params.PINION_X, params.CARRIAGE_FRONT_Y, params.PINION_CENTER_Z), (xlim_f[0] + 4, ylim_f[0] + 12), f"Pinion Bore (Ø {params.PINION_BORE_D:.0f} mm)\n(insert pocket sits just above bore)")

    # --- Panel 4 (Bottom-Right): Direct Bottom-Up View (Flipped carriage top-down, 3x M3 Gib Jaw) ---
    car_inv = car.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0)
    items_bot = [(car_inv, COLORS["blue"], 1.0)]
    for gx in (-24.0, 0.0, 24.0):
        items_bot.append(
            (_brass_insert(params.M3_INSERT_D, params.M3_INSERT_DEPTH, "-Z").translate((gx, -8.0, 44.0 + 0.4)), COLORS["brass"], 1.0)
        )
    proj_b, xlim_b, ylim_b = _render_scene(
        ax_bot, items_bot, azim_deg=0.0, elev_deg=-89.9, xlim_pad=(28.0, 28.0), ylim_pad=(18.0, 18.0)
    )
    for gx in (-24.0, 0.0, 24.0):
        _target_ring(ax_bot, proj_b, (gx, -8.0, 44.0), radius_mm=4.6)
    ax_bot.set_title("Direct Bottom Gib Jaw Face (-Z Facing Viewer): 3x M3 Preload Inserts", fontsize=10.8, fontweight="bold", pad=8)
    _callout(ax_bot, proj_b, (-24.0, -8.0, 44.0), (xlim_b[0] + 4, ylim_b[1] - 10), "Left M3\n(X = -24 mm)")
    _callout(ax_bot, proj_b, (0.0, -8.0, 44.0), (0.0, ylim_b[1] - 10), "Center M3\n(X = 0 mm, Y = 8 mm line)", ha="center")
    _callout(ax_bot, proj_b, (24.0, -8.0, 44.0), (xlim_b[1] - 4, ylim_b[1] - 10), "Right M3\n(X = +24 mm)", ha="right")
    _callout(ax_bot, proj_b, (-24.0, -21.0, 44.0), (xlim_b[0] + 4, ylim_b[0] + 10), "USB zip-tie slot\n(stays open — no insert)")

    fig.suptitle("Phase 1B — Carriage Inserts: 4x M3 + 3x M4 per Carriage (8x M3 + 6x M4 Total)", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.93])
    out = DOCS_IMG_DIR / "05b_phase1_carriage_inserts.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_05c_phase1_pan_tilt_inserts() -> Path:
    """Phase 1C: pan_tilt 2x Kadrick M4x8 inserts (3D context + direct -X cheek face view)."""
    fig, (ax_3d, ax_face) = plt.subplots(1, 2, figsize=(15.0, 6.2), dpi=180)
    fig.patch.set_facecolor("#f8fafc")

    parts = assembly.get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)
    pt_world = parts["pan_tilt"].translate((-params.PAN_PIVOT_X, -params.PAN_PIVOT_Y, -params.PAN_SHELF_TOP_Z))
    arrow_style = {"color": "#b45309", "linestyle": "-", "linewidth": 1.6, "alpha": 0.9}

    cheek_x = params.PT_CHEEK_INNER_DX  # +16.5 mm (-X inner face of 10 mm cheek)
    pt_z_local = params.TILT_PIVOT_Z - params.PAN_SHELF_TOP_Z
    tilt_zs = (pt_z_local, pt_z_local - params.TILT_ARC_R)

    # Panel 1: 3D Context (front-left looking into -X cheek face)
    items_3d = [(pt_world, COLORS["green"], 1.0)]
    lines_3d = []
    for tz in tilt_zs:
        ins = _brass_insert(params.M4_INSERT_D, params.PT_CHEEK_INSERT_DEPTH, "+X").translate((cheek_x - 15.0, params.TILT_PIVOT_DY, tz))
        items_3d.append((ins, COLORS["brass"], 1.0))
        lines_3d.append(((cheek_x - 16.0, params.TILT_PIVOT_DY, tz), (cheek_x, params.TILT_PIVOT_DY, tz), arrow_style))

    proj_3d, xlim_3d, ylim_3d = _render_scene(
        ax_3d, items_3d, azim_deg=135.0, elev_deg=22.0, xlim_pad=(28.0, 26.0), ylim_pad=(16.0, 18.0), extra_lines=lines_3d
    )
    ax_3d.set_title("3D Insertion Direction (-X Inner Face of 10 mm Cheek)", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_3d, proj_3d, (cheek_x - 15.0, params.TILT_PIVOT_DY, pt_z_local), (xlim_3d[1] - 4, ylim_3d[1] - 10), f"2x Kadrick M4x8 mm inserts\n(Ø {params.M4_INSERT_D:.1f} x {params.PT_CHEEK_INSERT_DEPTH:.1f} mm pocket)\nPress straight along +X", ha="right")
    _callout(ax_3d, proj_3d, (0.0, 10.0, 3.0), (xlim_3d[1] - 4, ylim_3d[0] + 8), "Base pan slots stay CLEAR\n(no inserts in horizontal base)", ha="right")

    # Panel 2: Direct -X Cheek Face View (azim=90, elev=0)
    items_f = [(pt_world, COLORS["green"], 1.0)]
    for tz in tilt_zs:
        ins_f = _brass_insert(params.M4_INSERT_D, params.PT_CHEEK_INSERT_DEPTH, "+X").translate((cheek_x - 0.4, params.TILT_PIVOT_DY, tz))
        items_f.append((ins_f, COLORS["brass"], 1.0))

    proj_f, xlim_f, ylim_f = _render_scene(
        ax_face, items_f, azim_deg=90.0, elev_deg=0.0, xlim_pad=(26.0, 26.0), ylim_pad=(16.0, 18.0)
    )
    for tz in tilt_zs:
        _target_ring(ax_face, proj_f, (cheek_x, params.TILT_PIVOT_DY, tz), radius_mm=4.6)

    ax_face.set_title("Direct -X Cheek Face (Facing Viewer): 2x Kadrick M4x8 Inserts", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_face, proj_f, (cheek_x, params.TILT_PIVOT_DY, tilt_zs[0]), (xlim_f[1] - 4, ylim_f[1] - 10), f"Upper Tilt Pivot M4x8\n(Z = +{tilt_zs[0]:.1f} mm above base)\n{params.PT_CHEEK_INSERT_DEPTH:.1f} mm deep in 10 mm cheek", ha="right")
    _callout(ax_face, proj_f, (cheek_x, params.TILT_PIVOT_DY, tilt_zs[1]), (xlim_f[0] + 4, ylim_f[0] + 12), f"Lower Tilt Arc Lock M4x8\n(Z = +{tilt_zs[1]:.1f} mm; {params.TILT_ARC_R:.1f} mm below pivot)")

    fig.suptitle("Phase 1C — Pan/Tilt Knuckle Inserts: 2x Kadrick M4x8 per Part (4x M4x8 Total)", fontsize=13.0, fontweight="bold")
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.91])
    out = DOCS_IMG_DIR / "05c_phase1_pan_tilt_inserts.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_05d_phase1_table_clamp_inserts() -> Path:
    """Phase 1D: table_clamp 3x M4 spine keyway inserts (3D context + direct front face view)."""
    from parts.table_clamp import make_table_clamp

    fig, (ax_3d, ax_face) = plt.subplots(1, 2, figsize=(15.0, 6.8), dpi=180)
    fig.patch.set_facecolor("#f8fafc")

    clamp_upright = (
        make_table_clamp()
        .translate((0.0, 0.0, -0.5 * params.CLAMP_WIDTH))
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 90.0)
    )
    y_key = params.CLAMP_SPINE_OUT_Y - params.CLAMP_KEY_DEPTH
    arrow_style = {"color": "#b45309", "linestyle": "-", "linewidth": 1.6, "alpha": 0.9}

    # Panel 1: 3D Context
    items_3d = [(clamp_upright, COLORS["clamp"], 1.0)]
    lines_3d = []
    for z_ins in params.CLAMP_SPINE_INSERT_ZS:
        ins = _brass_insert(params.M4_INSERT_D, params.M4_INSERT_DEPTH, "-Y").translate((0.0, y_key + 22.0, z_ins))
        items_3d.append((ins, COLORS["brass"], 1.0))
        lines_3d.append(((0.0, y_key + 23.0, z_ins), (0.0, y_key, z_ins), arrow_style))

    proj_3d, xlim_3d, ylim_3d = _render_scene(
        ax_3d, items_3d, azim_deg=148.0, elev_deg=18.0, xlim_pad=(42.0, 42.0), ylim_pad=(20.0, 22.0), extra_lines=lines_3d
    )
    ax_3d.set_title("3D Insertion Direction (Front 45° Spine Keyway)", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_3d, proj_3d, (0.0, y_key + 22.0, 2.0), (xlim_3d[1] - 4, ylim_3d[1] - 14), "3x M4 inserts per clamp\npressed square into 45° keyway floor", ha="right")
    _callout(ax_3d, proj_3d, (0.0, -56.0, -76.0), (xlim_3d[0] + 4, ylim_3d[0] + 14), "Lower jaw M8 screw hole\n(uses captured hex nut — NO insert)")

    # Panel 2: Direct Front Spine Face (azim=180, elev=0)
    items_f = [(clamp_upright, COLORS["clamp"], 1.0)]
    for z_ins in params.CLAMP_SPINE_INSERT_ZS:
        ins_f = _brass_insert(params.M4_INSERT_D, params.M4_INSERT_DEPTH, "-Y").translate((0.0, y_key - 0.4, z_ins))
        items_f.append((ins_f, COLORS["brass"], 1.0))

    proj_f, xlim_f, ylim_f = _render_scene(
        ax_face, items_f, azim_deg=180.0, elev_deg=0.0, xlim_pad=(44.0, 44.0), ylim_pad=(18.0, 20.0)
    )
    for z_ins in params.CLAMP_SPINE_INSERT_ZS:
        _target_ring(ax_face, proj_f, (0.0, y_key, z_ins), radius_mm=5.2)

    ax_face.set_title("Direct Front Spine Face (Facing Viewer): Exact Z Positions", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_face, proj_f, (0.0, y_key, params.CLAMP_SPINE_INSERT_ZS[0]), (xlim_f[1] - 4, ylim_f[1] - 16), "Top M4: Z = +2.0 mm\n(centerline of 45° keyway)", ha="right")
    _callout(ax_face, proj_f, (0.0, y_key, params.CLAMP_SPINE_INSERT_ZS[1]), (xlim_f[0] + 4, ylim_f[0] + 0.50 * (ylim_f[1] - ylim_f[0])), "Middle M4: Z = -38.0 mm\n(40 mm below top)")
    _callout(ax_face, proj_f, (0.0, y_key, params.CLAMP_SPINE_INSERT_ZS[2]), (xlim_f[1] - 4, ylim_f[0] + 18), "Bottom M4: Z = -72.0 mm\n(34 mm below middle)", ha="right")

    fig.suptitle("Phase 1D — Rear Table Clamp Inserts: 3x M4 per Clamp (6x M4 Total)", fontsize=13.0, fontweight="bold")
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.91])
    out = DOCS_IMG_DIR / "05d_phase1_table_clamp_inserts.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_05e_phase1_riser_inserts() -> Path:
    """Phase 1E: riser 2x M4 stepped head inserts (full 270 mm 3D context + zoomed direct head face)."""
    from parts.riser import make_riser

    fig, (ax_3d, ax_face) = plt.subplots(1, 2, figsize=(15.0, 7.0), dpi=180)
    fig.patch.set_facecolor("#f8fafc")

    riser_upright = (
        make_riser()
        .translate((0.0, 0.0, -0.5 * params.RISER_WIDTH))
        .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), -90.0)
        .translate((0.0, params.CLAMP_SPINE_OUT_Y, 0.0))
    )
    y_head = params.CLAMP_SPINE_OUT_Y + params.RISER_BAR_T + params.RISER_HEAD_STANDOFF
    z_center = params.RISER_RAIL_CENTER_L
    z_holes = (z_center + 7.0, z_center - 7.0)
    arrow_style = {"color": "#b45309", "linestyle": "-", "linewidth": 1.6, "alpha": 0.9}

    # Panel 1: Full 270 mm upright 3D context
    items_3d = [(riser_upright, COLORS["teal"], 1.0)]
    lines_3d = []
    for z_h in z_holes:
        ins = _brass_insert(params.M4_INSERT_D, params.M4_INSERT_DEPTH, "-Y").translate((0.0, y_head + 22.0, z_h))
        items_3d.append((ins, COLORS["brass"], 1.0))
        lines_3d.append(((0.0, y_head + 23.0, z_h), (0.0, y_head, z_h), arrow_style))

    proj_3d, xlim_3d, ylim_3d = _render_scene(
        ax_3d, items_3d, azim_deg=148.0, elev_deg=16.0, xlim_pad=(48.0, 48.0), ylim_pad=(20.0, 22.0), extra_lines=lines_3d
    )
    ax_3d.set_title("3D Context: Full 270 mm Slotted Riser", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_3d, proj_3d, (0.0, params.CLAMP_SPINE_OUT_Y + 6.0, 190.0), (xlim_3d[1] - 4, ylim_3d[1] - 24), "Long height adjustment slot\n(M4 clamping bolts pass through — NO inserts)", ha="right")
    _callout(ax_3d, proj_3d, (0.0, y_head + 22.0, z_center), (xlim_3d[0] + 4, ylim_3d[0] + 24), "Stepped Rail Head (bottom):\n2x M4 inserts along -Y")

    # Panel 2: Zoomed Direct Front Face on Stepped Head (azim=180, elev=0)
    items_f = [(riser_upright, COLORS["teal"], 1.0)]
    for z_h in z_holes:
        ins_f = _brass_insert(params.M4_INSERT_D, params.M4_INSERT_DEPTH, "-Y").translate((0.0, y_head - 0.4, z_h))
        items_f.append((ins_f, COLORS["brass"], 1.0))

    proj_f, xlim_f, ylim_f = _render_scene(
        ax_face, items_f, azim_deg=180.0, elev_deg=0.0, xlim_pad=(24.0, 24.0), ylim_pad=(10.0, 10.0)
    )
    # Crop zoom strictly to the stepped rail head (first ~68 mm of riser)
    uc, vc = proj_f((0.0, y_head, z_center))
    ax_face.set_xlim(uc - 42.0, uc + 42.0)
    ax_face.set_ylim(vc - 36.0, vc + 36.0)
    xlim_f = (uc - 42.0, uc + 42.0)
    ylim_f = (vc - 36.0, vc + 36.0)

    for z_h in z_holes:
        _target_ring(ax_face, proj_f, (0.0, y_head, z_h), radius_mm=4.4)

    ax_face.set_title("Direct Stepped Head Face (Zoomed, Facing Viewer): 2x M4", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_face, proj_f, (0.0, y_head, z_holes[0]), (xlim_f[1] - 3, ylim_f[1] - 10), f"Upper M4: +7.0 mm above rail center\n(L = {z_holes[0]:.1f} mm from end)", ha="right")
    _callout(ax_face, proj_f, (0.0, y_head, z_holes[1]), (xlim_f[1] - 3, ylim_f[0] + 10), f"Lower M4: -7.0 mm below rail center\n(L = {z_holes[1]:.1f} mm; 14.0 mm rail_table pitch)", ha="right")
    _callout(ax_face, proj_f, (0.0, params.CLAMP_SPINE_OUT_Y, z_center + 28.0), (xlim_f[0] + 3, ylim_f[1] - 12), "Height slot starts above head\n(clear — no insert)")

    fig.suptitle("Phase 1E — Slotted Riser Inserts: 2x M4 per Riser (4x M4 Total)", fontsize=13.0, fontweight="bold")
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.91])
    out = DOCS_IMG_DIR / "05e_phase1_riser_inserts.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_05f_phase1_thumb_caps() -> Path:
    """Phase 1F: lock_thumb_cap press-fit assembly (2x M4x80 slide-lock knobs + top pocket view)."""
    from parts.rack_lock import make_lock_thumb_cap

    fig, (ax_3d, ax_top) = plt.subplots(1, 2, figsize=(15.0, 6.2), dpi=180)
    fig.patch.set_facecolor("#f8fafc")
    arrow_style = {"color": "#b45309", "linestyle": "-", "linewidth": 1.6, "alpha": 0.9}

    # Panel 1: 3D press-fit context (both Side & Rear slide locks press M4x80 SHCS shank-first)
    cap_left = make_lock_thumb_cap().translate((0.0, 0.0, 0.0))
    shcs_head = cq.Workplane("XY").circle(3.5).extrude(4.0).translate((0.0, 0.0, 96.0))
    shcs_shaft = cq.Workplane("XY").circle(2.0).extrude(params.SLIDE_LOCK_SCREW_LEN).translate((0.0, 0.0, 16.0))

    items_3d = [
        (cap_left, COLORS["red"], 1.0),
        (shcs_head, COLORS["silver"], 1.0),
        (shcs_shaft, COLORS["silver"], 1.0),
    ]
    lines_3d = [
        ((0.0, 0.0, 96.0), (0.0, 0.0, 12.0), arrow_style),
    ]
    proj_3d, xlim_3d, ylim_3d = _render_scene(
        ax_3d, items_3d, azim_deg=210.0, elev_deg=20.0, xlim_pad=(46.0, 46.0), ylim_pad=(14.0, 16.0), extra_lines=lines_3d
    )
    ax_3d.set_title("3D Press-Fit Direction (Shank-First, 2x Total)", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_3d, proj_3d, (0.0, 0.0, 96.0), (xlim_3d[0] + 4, ylim_3d[1] - 12), "M4 x 80 mm fully-threaded SHCS\n(longer >= 80 mm fine; must have >= 65 mm threads)\nDrop shank-first through Ø 4.4 mm bore")
    _callout(ax_3d, proj_3d, (0.0, 0.0, 6.0), (xlim_3d[1] - 4, ylim_3d[0] + 18), "2x Red lock_thumb_cap (1 Side + 1 Rear)\n~71.5 mm exposed shank clears 58 mm drop\n(Rear risers use M4x25 + Teks 5/8\" washers — no caps)", ha="right")

    # Panel 2: Direct Top-Down Pocket Face (azim=0, elev=-89.9)
    cap_top = make_lock_thumb_cap()
    proj_t, xlim_t, ylim_t = _render_scene(
        ax_top, [(cap_top, COLORS["red"], 1.0)], azim_deg=0.0, elev_deg=-89.9, xlim_pad=(16.0, 16.0), ylim_pad=(14.0, 16.0)
    )
    _target_ring(ax_top, proj_t, (0.0, 0.0, 12.0), radius_mm=5.0)
    ax_top.set_title("Direct Top-Down Pocket View (Facing Viewer)", fontsize=11.0, fontweight="bold", pad=8)
    _callout(ax_top, proj_t, (2.6, 1.5, 12.0), (xlim_t[1] - 2, ylim_t[1] - 6), "Ø 7.05 x 3.5 mm press-fit pocket\n(captures knurled M4 SHCS head)", ha="right")
    _callout(ax_top, proj_t, (0.0, 0.0, 12.0), (xlim_t[0] + 2, ylim_t[0] + 6), "Ø 4.4 mm thru bore\n(press head flush with pliers/vise + cloth)")

    fig.suptitle("Phase 1F — Press-Fit Slide-Lock Thumb Caps: 2x Red lock_thumb_cap Knobs", fontsize=13.0, fontweight="bold")
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.91])
    out = DOCS_IMG_DIR / "05f_phase1_thumb_caps.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def render_all(targets: list[str] | None = None) -> list[Path]:
    DOCS_IMG_DIR.mkdir(parents=True, exist_ok=True)
    registry = {
        "01": render_01_overview,
        "02": render_02_carriage_exploded,
        "03a": render_03a_phase3_pan_tilt_stage,
        "03b": render_03b_phase4_camera_cradle_mount,
        "03c": render_03c_phase4_lenses_and_cabling,
        "04": render_04_table_clamp_riser_modes,
        "05a": render_05a_phase1_rail_inserts,
        "05b": render_05b_phase1_carriage_inserts,
        "05c": render_05c_phase1_pan_tilt_inserts,
        "05d": render_05d_phase1_table_clamp_inserts,
        "05e": render_05e_phase1_riser_inserts,
        "05f": render_05f_phase1_thumb_caps,
    }
    selected = targets if targets else list(registry.keys())
    outputs = []
    for key in selected:
        p = registry[key]()
        print(f"Rendered {p}")
        outputs.append(p)
    return outputs


if __name__ == "__main__":
    render_all(sys.argv[1:] or None)
