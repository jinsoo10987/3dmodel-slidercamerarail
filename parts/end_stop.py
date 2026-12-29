"""Positive screwed end-stop cap for both ends of the slider rail (print 2x).

Print orientation (sitting flat on XY plane, Z = 0):
- Outer flat end face sits on Z = 0; inner keying plug protrudes upward (+Z).
- Symmetric across Y -> -Y so the exact same printed part bolts onto BOTH the
  left (-X) and right (+X) rail ends (rotated 180 deg around the wall normal).
- Includes symmetric zip-tie cable-anchor slots on top/bottom ears for routing
  the Swing Optix USB 3.0 cable cleanly off either end of the rail.
"""

from __future__ import annotations

import cadquery as cq

import params


def make_end_stop(**overrides) -> cq.Workplane:
    """Build a symmetric dual-screw rail end-stop cap with anti-rotation plug."""
    cfg = {
        "rail_height": params.RAIL_HEIGHT,
        "rail_depth": params.RAIL_DEPTH,
        "rail_back_t": params.RAIL_BACK_T,
        "rail_neck_y": params.RAIL_NECK_Y,
        "rail_dove_flare": params.RAIL_DOVE_FLARE,
        "cap_thick": params.END_STOP_THICK,
        "plug_depth": params.END_STOP_PLUG_DEPTH,
        "screw_z": params.END_STOP_SCREW_Z,
        "screw_y": params.END_STOP_SCREW_Y,
        "m3_clear_d": params.M3_CLEAR_D,
        "m3_head_d": params.M3_HEAD_D,
        "m3_head_h": params.M3_HEAD_H,
    }
    cfg.update(overrides)

    half_h = 0.5 * cfg["rail_height"]
    neck_half_h = half_h - cfg["rail_dove_flare"]
    neck_x = cfg["rail_neck_y"]
    flare_end_x = neck_x + cfg["rail_dove_flare"]
    depth = cfg["rail_depth"]
    cap_t = cfg["cap_thick"]
    plug_h = cfg["plug_depth"]

    # In print coords:
    # X: [0, depth] (maps to Y_wall: 0 = wall side, depth = front side)
    # Y: [-half_h, +half_h] (maps to Z_wall, symmetric!)
    # Z: [0, cap_t + plug_h] (Z=0 = outer end face; Z=cap_t = rail abutment plane)
    cap_profile_xy = [
        (0.0, -neck_half_h),
        (neck_x, -neck_half_h),
        (flare_end_x, -half_h),
        (depth, -half_h),
        (depth, half_h),
        (flare_end_x, half_h),
        (neck_x, neck_half_h),
        (0.0, neck_half_h),
    ]

    cap = cq.Workplane("XY").polyline(cap_profile_xy).close().extrude(cap_t)

    # Central keying plug entering the rail pocket (clears rack teeth at |Y| <= 15.0 mm)
    plug_x_min = cfg["rail_back_t"] + 0.5
    plug_x_max = depth - 0.5
    plug_w = plug_x_max - plug_x_min
    plug_cx = 0.5 * (plug_x_min + plug_x_max)
    plug_span_y = 29.0  # Y in [-14.5, +14.5], clearing rack tip at -16.625 in both orientations

    plug = (
        cq.Workplane("XY")
        .workplane(offset=cap_t)
        .center(plug_cx, 0.0)
        .rect(plug_w, plug_span_y)
        .extrude(plug_h)
    )
    part = cap.union(plug)

    # 2 x M3 counterbored screw holes (counterbore on outer face Z = 0..m3_head_h)
    for sign_y in (-1.0, 1.0):
        sx = cfg["screw_y"]
        sy = sign_y * cfg["screw_z"]
        thru = (
            cq.Workplane("XY")
            .center(sx, sy)
            .circle(0.5 * cfg["m3_clear_d"])
            .extrude(cap_t + plug_h + 1.0)
        )
        cbore = (
            cq.Workplane("XY")
            .center(sx, sy)
            .circle(0.5 * cfg["m3_head_d"])
            .extrude(cfg["m3_head_h"])
        )
        part = part.cut(thru).cut(cbore)

    # Front zip-tie pass-through slot on outer face for anchoring USB 3.0 cable at rail end
    tie_slot = (
        cq.Workplane("XY")
        .workplane(offset=1.6)
        .center(depth - 2.2, 0.0)
        .rect(2.2, 12.0)
        .extrude(2.8)
    )
    part = part.cut(tie_slot)

    return part


if __name__ == "__main__":
    part = make_end_stop()
    bb = part.val().BoundingBox()
    print(f"end_stop valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
