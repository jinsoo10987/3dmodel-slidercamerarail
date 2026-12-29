"""One-piece slider rail segment with 45-degree captive dovetails and integrated rack.

Print orientation (sitting flat on XY plane, Z = 0):
- Back wall-mounting face lies flat on Z = 0 (no overhangs > 45 deg, 0 supports).
- X: longitudinal travel axis [-L/2, +L/2], L = num_teeth * pi * module.
- Y: rail cross-section height [-31, +31] (+Y = mounted top +Z_wall; -Y = mounted bottom -Z_wall).
- Z: stand-off depth [0, 16] (+Z = mounted outward normal +Y_wall).
"""

from __future__ import annotations

import math
import cadquery as cq

import params
from parts.gears import make_rack_solid


def _teardrop_hole_yz(radius: float) -> list[tuple[float, float]]:
    """Return 2D polygon in (Y, Z) for a horizontal hole along X with 45-deg teardrop roof."""
    pts: list[tuple[float, float]] = []
    # Arc from +45 deg around bottom to +135 deg (going clockwise via -90 deg)
    # In standard angle around center: roof tangents meet at 45 deg and 135 deg, apex at (0, r*sqrt(2))
    steps = 24
    start_ang = math.radians(135.0)
    end_ang = math.radians(405.0)  # 360 + 45
    for i in range(steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / steps)
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    pts.append((0.0, radius * math.sqrt(2.0)))
    return pts


def make_rail(num_teeth: int = params.WALL_RAIL_TEETH, **overrides) -> cq.Workplane:
    """Build a parameterized rack-and-pinion dovetail rail segment."""
    cfg = {
        "module": params.GEAR_MODULE,
        "pressure_angle_deg": params.PRESSURE_ANGLE_DEG,
        "rack_face_width": params.RACK_FACE_WIDTH,
        "rail_height": params.RAIL_HEIGHT,
        "rail_depth": params.RAIL_DEPTH,
        "rail_back_t": params.RAIL_BACK_T,
        "rail_neck_y": params.RAIL_NECK_Y,
        "rail_dove_flare": params.RAIL_DOVE_FLARE,
        "pocket_half_h": params.RAIL_POCKET_HALF_H,
        "wall_screw_d": params.WALL_SCREW_D,
        "wall_screw_cbore_d": params.WALL_SCREW_CBORE_D,
        "wall_screw_cbore_depth": params.WALL_SCREW_CBORE_DEPTH,
        "wall_screw_count": params.WALL_SCREW_COUNT,
        "dual_bolt_ends": False,
        "wall_screw_y2": params.TABLE_RAIL_SCREW_Z2,
        "end_insert_d": params.M3_INSERT_D,
        "end_insert_depth": params.M3_INSERT_DEPTH,
        "end_screw_z": params.END_STOP_SCREW_Z,
        "end_screw_y": params.END_STOP_SCREW_Y,
        "add_scale_marks": True,
    }
    cfg.update(overrides)

    pitch = math.pi * cfg["module"]
    length = num_teeth * pitch
    half_len = 0.5 * length

    half_h = 0.5 * cfg["rail_height"]
    neck_half_h = half_h - cfg["rail_dove_flare"]
    neck_z = cfg["rail_neck_y"]
    flare_end_z = neck_z + cfg["rail_dove_flare"]
    depth = cfg["rail_depth"]
    back_t = cfg["rail_back_t"]
    p_half = cfg["pocket_half_h"]

    # 1. Extrude main dovetail + pocket body along X (sketch in YZ plane: horizontal=Y, vertical=Z)
    profile_yz = [
        (-neck_half_h, 0.0),
        (neck_half_h, 0.0),
        (neck_half_h, neck_z),
        (half_h, flare_end_z),
        (half_h, depth),
        (p_half, depth),
        (p_half, back_t),
        (-p_half, back_t),
        (-p_half, depth),
        (-half_h, depth),
        (-half_h, flare_end_z),
        (-neck_half_h, neck_z),
    ]
    body = (
        cq.Workplane("YZ")
        .workplane(offset=-half_len)
        .polyline(profile_yz)
        .close()
        .extrude(length)
    )

    # 2. Union integrated XY-plane rack along the lower pocket wall (Y = -p_half, teeth pointing +Y)
    rack_pitch_y = -p_half + 1.25 * cfg["module"]
    rack = make_rack_solid(
        num_teeth=num_teeth,
        module=cfg["module"],
        pressure_angle_deg=cfg["pressure_angle_deg"],
        face_width=cfg["rack_face_width"],
        base_height=1.5,
    ).translate((0.0, rack_pitch_y, back_t))
    rail = body.union(rack)

    # 3. Cut flat-bottom counterbored #8 OSB mounting screw holes in the 6 mm backplate
    screw_y = 7.0  # upper half of pocket floor, clear of rack teeth
    if length < 80.0:
        screw_xs = [0.0]
    else:
        n_screws = max(2, int(cfg["wall_screw_count"]))
        margin = 32.0
        span = length - 2.0 * margin
        screw_xs = [-0.5 * span + i * (span / (n_screws - 1)) for i in range(n_screws)]

    screw_pts = [(x, screw_y) for x in screw_xs]
    if cfg["dual_bolt_ends"] and len(screw_xs) >= 2:
        screw_pts.append((screw_xs[0], cfg["wall_screw_y2"]))
        screw_pts.append((screw_xs[-1], cfg["wall_screw_y2"]))
    rail = (
        rail.faces(">Z[-2]")  # pocket floor at Z = back_t
        .workplane()
        .pushPoints(screw_pts)
        .cboreHole(
            cfg["wall_screw_d"],
            cfg["wall_screw_cbore_d"],
            cfg["wall_screw_cbore_depth"],
            depth=back_t + 1.0,
        )
    )

    # 4. Cut M3 heat-set insert pockets (teardrop roof for clean horizontal printing) at both X ends
    td_r = 0.5 * cfg["end_insert_d"]
    td_poly = _teardrop_hole_yz(td_r)
    ins_depth = cfg["end_insert_depth"]
    for sign_x in (-1.0, 1.0):
        x_start = sign_x * half_len
        extrude_dx = -sign_x * ins_depth
        for sign_y in (-1.0, 1.0):
            cy = sign_y * cfg["end_screw_z"]
            cz = cfg["end_screw_y"]
            shifted_poly = [(cy + py, cz + pz) for py, pz in td_poly]
            pocket_cut = (
                cq.Workplane("YZ")
                .workplane(offset=x_start)
                .polyline(shifted_poly)
                .close()
                .extrude(extrude_dx)
            )
            rail = rail.cut(pocket_cut)

    # 5. Emboss/engrave 10 mm / 50 mm index scale ticks along the upper front land (Y in [20, 31], Z = depth)
    if cfg["add_scale_marks"] and length >= 60.0:
        max_tick_mm = int((half_len - 10.0) // 10) * 10
        tick_boxes: list[cq.Workplane] = []
        for mm in range(-max_tick_mm, max_tick_mm + 1, 10):
            if mm == 0:
                tick_w, tick_h, tick_d = 1.0, 8.0, 0.6
            elif mm % 50 == 0:
                tick_w, tick_h, tick_d = 0.8, 6.2, 0.5
            else:
                tick_w, tick_h, tick_d = 0.6, 3.8, 0.4
            tick_cy = p_half + 0.5 * tick_h + 1.0
            tick = (
                cq.Workplane("XY")
                .workplane(offset=depth - tick_d)
                .center(float(mm), tick_cy)
                .rect(tick_w, tick_h)
                .extrude(tick_d + 0.1)
            )
            tick_boxes.append(tick)
        if tick_boxes:
            combined_ticks = tick_boxes[0]
            for tb in tick_boxes[1:]:
                combined_ticks = combined_ticks.union(tb)
            rail = rail.cut(combined_ticks)

    return rail


if __name__ == "__main__":
    part = make_rail()
    bb = part.val().BoundingBox()
    print(f"rail valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
