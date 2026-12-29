"""Modular edge-printed gusseted riser linking `table_clamp` to `rail_table` (print 2x).

Print orientation (sitting flat on XY plane, Z = 0):
- Lies flat on its `-X_local = -14.0 mm` side (`Z_print = X_local + 14.0`, `0 .. 28.0 mm`),
  so continuous filament perimeters run along the full column height with zero overhangs
  and maximum bending resistance.
- `X_print = Z_table - 17.0` (`0.0` = clamp top deck; `163.0` = rail centerline; `182.0` = top).
- `Y_print = Y_table` (`-48.0 .. +16.0` foot on clamp deck; `-22.0 .. -10.0` vertical column;
  `Y_table = -10.0` flat rail-mounting head face).
"""

from __future__ import annotations

import math
import cadquery as cq

import params


def _teardrop_xz(radius: float) -> list[tuple[float, float]]:
    """2D hole profile in (X_print, Z_print) with 45-deg teardrop roof pointing +Z_print."""
    pts: list[tuple[float, float]] = []
    steps = 24
    start_ang = math.radians(135.0)
    end_ang = math.radians(405.0)
    for i in range(steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / steps)
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    pts.append((0.0, radius * math.sqrt(2.0)))
    return pts


def make_riser(rail_height: float = params.TABLE_RISER_HEIGHT, **overrides) -> cq.Workplane:
    """Build an edge-printed modular riser for the given tabletop-to-rail centerline height."""
    cfg = {
        "width": params.RISER_WIDTH,             # 28.0 mm
        "base_t": params.RISER_BASE_T,           # 8.0 mm
        "clamp_top_z": params.CLAMP_PAD_RECESS + params.CLAMP_TOP_JAW_T,  # 17.0 mm
        "rail_back_y": params.RISER_RAIL_BACK_Y, # -10.0 mm
        "col_t": params.RISER_COL_T,             # 12.0 mm
        "deck_y_min": params.CLAMP_DECK_Y_MIN,   # -48.0 mm
        "deck_y_max": params.CLAMP_DECK_Y_MAX,   # +16.0 mm
        "screw_z1": 7.0,
        "screw_z2": params.TABLE_RAIL_SCREW_Z2,  # -7.0 mm
        "m4_clear_d": params.M4_CLEAR_D,
        "m4_insert_d": params.M4_INSERT_D,
        "m4_insert_depth": params.M4_INSERT_DEPTH,
    }
    cfg.update(overrides)

    width = cfg["width"]             # 28.0 mm
    half_w = 0.5 * width             # 14.0 mm
    base_t = cfg["base_t"]           # 8.0 mm
    z_base = cfg["clamp_top_z"]      # 17.0 mm
    x_rail_center = rail_height - z_base  # 180.0 - 17.0 = 163.0 mm
    x_top = x_rail_center + 19.0     # 182.0 mm (12 mm solid boss above +7.0 screw)

    y_rail = cfg["rail_back_y"]      # -10.0 mm
    y_col_back = y_rail - cfg["col_t"]  # -22.0 mm
    y_foot_min = cfg["deck_y_min"]   # -48.0 mm
    y_foot_max = cfg["deck_y_max"]   # +16.0 mm

    # 1. Single continuous gusseted profile in XY (extruded Z_print = 0 .. 28.0 mm -> 0 overhangs!)
    # Leaves rear bolts at Y = -40.0 mm (X_print = 0..8) and front bolts at Y = +8.0 mm (X_print = 0..8)
    # 100% open above X_print = 8.0 mm for vertical hex-key tightening!
    profile_xy = [
        (0.0, y_foot_min),
        (base_t, y_foot_min),
        (base_t, -33.0),
        (base_t + 16.0, -31.0),
        (x_rail_center - 30.0, y_col_back),
        (x_top, y_col_back),
        (x_top, y_rail),
        (base_t + 16.0, y_rail),
        (base_t, -1.0),
        (base_t, y_foot_max),
        (0.0, y_foot_max),
    ]
    riser = cq.Workplane("XY").polyline(profile_xy).close().extrude(width)

    # 2. Cut 4 x M4 base mounting holes through the 8 mm foot (axis along X_print, Y_print in {-40, +8})
    # Cross-section in (Y_print, Z_print) -> 45-deg teardrop roof pointing +Z_print
    td_clear = _teardrop_xz(0.5 * cfg["m4_clear_d"])
    yz_foot = cq.Plane(origin=(-0.2, 0.0, 0.0), xDir=(0.0, 1.0, 0.0), normal=(1.0, 0.0, 0.0))
    for by in params.CLAMP_BOLT_YS:  # (-40.0, +8.0)
        for bx_off in params.CLAMP_BOLT_XS:  # (-8.5, +8.5)
            cz = half_w + bx_off
            poly = [(by + py, cz + pz) for py, pz in td_clear]
            hole = (
                cq.Workplane(yz_foot)
                .polyline(poly)
                .close()
                .extrude(base_t + 1.0)
            )
            riser = riser.cut(hole)

    # 3. Cut 2 x M4 brass heat-set insert pockets into the rail-facing head (Y_print = y_rail = -10.0 mm)
    td_ins = _teardrop_xz(0.5 * cfg["m4_insert_d"])
    xz_head = cq.Plane(origin=(0.0, y_rail + 0.2, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
    for sz in (cfg["screw_z1"], cfg["screw_z2"]):
        cx = x_rail_center + sz
        poly = [(cx + px, half_w + pz) for px, pz in td_ins]
        ins_cut = (
            cq.Workplane(xz_head)
            .polyline(poly)
            .close()
            .extrude(cfg["m4_insert_depth"] + 0.2)
        )
        riser = riser.cut(ins_cut)

    # 4. Cut lightweight triangular/slot lightening windows in the middle column web (still >= 6 mm walls)
    win_pts = [
        (base_t + 26.0, y_col_back + 3.5),
        (x_rail_center - 34.0, y_col_back + 3.5),
        (x_rail_center - 34.0, y_rail - 3.5),
        (base_t + 26.0, y_rail - 3.5),
    ]
    # Keep web solid if column is short; cut weight-relief dimples on +Z_print face only if tall
    if x_rail_center > 100.0:
        for wx in range(int(base_t + 34), int(x_rail_center - 36), 28):
            pocket = (
                cq.Workplane("XY")
                .workplane(offset=width - 5.0)
                .center(float(wx), 0.5 * (y_col_back + y_rail))
                .rect(16.0, 5.5)
                .extrude(5.5)
            )
            riser = riser.cut(pocket)

    return riser


if __name__ == "__main__":
    part = make_riser()
    bb = part.val().BoundingBox()
    print(f"riser valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
