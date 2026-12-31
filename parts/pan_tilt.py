"""2-axis (+/-15 deg) fine pan/tilt L-knuckle with separate positively locked axes.

Print orientation (sitting flat on XY plane, Z = 0):
- Horizontal pan flange sits flat on Z = 0 (aligned directly with mounted wall axes:
  origin (0, 0, 0) = pan pivot on top of carriage pan shelf!).
- Pan axis: vertical M4 pivot hole at (0, 0) + curved +/-15 deg arc slot at R = 18.0 mm
  centered on (0, +18.0).
- Tilt axis: gusseted 10.0 mm vertical cheek on the outer +X side of `camera_cradle`
  (`Y in [+24.5, +39.5]`, `X in [+16.5, +26.5]`), carrying two Kadrick `M4 x 8 mm`
  heat-set insert pockets (`Ø 5.1 x 8.5 mm`) opening toward `-X` (`X = +16.5`).
  `camera_cradle` stays unchanged (`X in [+11.0, +16.5]`), bolting from `-X` into the
  cheek while staying clear of the 50 mm rear Micro-USB 3.0 corridor (`X <= +4.5`).
"""

from __future__ import annotations

import math
import cadquery as cq

import params


def make_curved_slot_solid(
    radius: float,
    center_angle_deg: float,
    half_span_deg: float,
    slot_width: float,
    height: float,
) -> cq.Workplane:
    """Build an extruded curved stadium arc-slot cutter in XY centered around (0, 0)."""
    a1 = math.radians(center_angle_deg - half_span_deg)
    a2 = math.radians(center_angle_deg + half_span_deg)
    am = math.radians(center_angle_deg)

    r_in = radius - 0.5 * slot_width
    r_out = radius + 0.5 * slot_width

    p_in_1 = (r_in * math.cos(a1), r_in * math.sin(a1))
    p_in_m = (r_in * math.cos(am), r_in * math.sin(am))
    p_in_2 = (r_in * math.cos(a2), r_in * math.sin(a2))

    p_out_2 = (r_out * math.cos(a2), r_out * math.sin(a2))
    p_out_m = (r_out * math.cos(am), r_out * math.sin(am))
    p_out_1 = (r_out * math.cos(a1), r_out * math.sin(a1))

    sector = (
        cq.Workplane("XY")
        .moveTo(*p_in_1)
        .threePointArc(p_in_m, p_in_2)
        .lineTo(*p_out_2)
        .threePointArc(p_out_m, p_out_1)
        .close()
        .extrude(height)
    )
    end1 = (
        cq.Workplane("XY")
        .center(radius * math.cos(a1), radius * math.sin(a1))
        .circle(0.5 * slot_width)
        .extrude(height)
    )
    end2 = (
        cq.Workplane("XY")
        .center(radius * math.cos(a2), radius * math.sin(a2))
        .circle(0.5 * slot_width)
        .extrude(height)
    )
    return sector.union(end1).union(end2)


def make_pan_tilt(**overrides) -> cq.Workplane:
    """Build the 2-axis pan/tilt L-knuckle."""
    cfg = {
        "max_deg": params.PAN_TILT_MAX_DEG,
        "base_thick": params.PT_BASE_THICK,
        "pan_arc_r": params.PAN_ARC_R,
        "cheek_thick": params.PT_CHEEK_THICK,
        "cheek_x_min": params.PT_CHEEK_INNER_DX,
        "tilt_dy": params.TILT_PIVOT_DY,
        "tilt_z": params.TILT_PIVOT_Z - params.PAN_SHELF_TOP_Z,  # 13.5 - (-18.0) = 31.5 mm
        "tilt_arc_r": params.TILT_ARC_R,
        "m4_pivot_d": params.M4_PIVOT_D,
        "m4_clear_d": params.M4_CLEAR_D,
        "m4_insert_d": params.M4_INSERT_D,
        "m4_insert_depth": params.PT_CHEEK_INSERT_DEPTH,
    }
    cfg.update(overrides)

    base_t = cfg["base_thick"]                       # 6.0 mm
    cheek_x_min = cfg["cheek_x_min"]                 # +16.5 mm (-X face mates flush to camera_cradle +X face)
    cheek_x_max = cheek_x_min + cfg["cheek_thick"]   # +26.5 mm (10.0 mm thick for 8.5 mm Kadrick M4x8 pockets)
    tilt_y = cfg["tilt_dy"]                          # 32.5 mm
    tilt_z = cfg["tilt_z"]                           # 31.5 mm
    tilt_lock_z = tilt_z - cfg["tilt_arc_r"]         # 15.5 mm

    # 1. Horizontal pan base plate (Z = 0 .. base_t):
    # Rounded rear R = 7.5 mm around (0, 0) clears carriage pawl boss (Y = -8.5 mm) at all pan angles!
    rear_disk = cq.Workplane("XY").circle(7.5).extrude(base_t)
    front_plate_pts = [
        (-7.5, 0.0),
        (-11.5, 14.0),
        (-11.5, 24.5),
        (cheek_x_min, 24.5),
        (cheek_x_min, 39.5),
        (cheek_x_max, 39.5),
        (cheek_x_max, 16.0),
        (7.5, 0.0),
    ]
    front_plate = cq.Workplane("XY").polyline(front_plate_pts).close().extrude(base_t)
    part = rear_disk.union(front_plate)

    # 2. Vertical tilt cheek at X in [cheek_x_min, cheek_x_max] ([+16.5, +26.5]), Y in [24.5, 39.5]
    # Sits on outer +X side of camera_cradle so the 50 mm rear Micro-USB 3.0 space (X <= +4.5) stays 100% clear!
    cheek_y_min = 24.5
    cheek_y_max = 39.5
    cheek_top_z = tilt_z + 7.0
    cheek = (
        cq.Workplane("XY")
        .center(0.5 * (cheek_x_min + cheek_x_max), 0.5 * (cheek_y_min + cheek_y_max))
        .rect(cfg["cheek_thick"], cheek_y_max - cheek_y_min)
        .extrude(cheek_top_z)
    )
    part = part.union(cheek)

    # 3. Stiffening gusset rib on outer +X portion of cheek (X in [cheek_x_min + 1.5, cheek_x_max]),
    # staying strictly outside camera_cradle (X <= cheek_x_min = 16.5) at all tilt angles!
    gusset_x_min = cheek_x_min + 1.5
    gusset_yz = [
        (16.0, base_t),
        (cheek_y_min, base_t),
        (cheek_y_min, tilt_z - 5.0),
    ]
    gusset = (
        cq.Workplane("YZ")
        .workplane(offset=gusset_x_min)
        .polyline(gusset_yz)
        .close()
        .extrude(cheek_x_max - gusset_x_min)
    )
    part = part.union(gusset)

    # 4. Cut pan pivot hole at (0, 0) and curved +/-15 deg pan-lock slot at R = 18.0 mm (+Y = 90 deg)
    pan_pivot_cut = cq.Workplane("XY").circle(0.5 * cfg["m4_pivot_d"]).extrude(base_t + 1.0)
    pan_slot_cut = make_curved_slot_solid(
        radius=cfg["pan_arc_r"],
        center_angle_deg=90.0,
        half_span_deg=cfg["max_deg"],
        slot_width=cfg["m4_clear_d"],
        height=base_t + 1.0,
    )
    part = part.cut(pan_pivot_cut).cut(pan_slot_cut)

    # 5. Cut 2 x M4 heat-set insert pockets (with 45-deg teardrop roofs) into -X cheek face (X = cheek_x_min)
    r_ins = 0.5 * cfg["m4_insert_d"]
    steps = 24
    td_pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        ang = math.radians(135.0) + math.radians(270.0) * (i / steps)
        td_pts.append((r_ins * math.cos(ang), r_ins * math.sin(ang)))
    td_pts.append((0.0, r_ins * math.sqrt(2.0)))

    for cz in (tilt_z, tilt_lock_z):
        poly = [(tilt_y + py, cz + pz) for py, pz in td_pts]
        ins_cut = (
            cq.Workplane("YZ")
            .workplane(offset=cheek_x_min - 0.2)
            .polyline(poly)
            .close()
            .extrude(cfg["m4_insert_depth"] + 0.2)
        )
        part = part.cut(ins_cut)

    # 6. Engrave 0-deg center index mark on front edge of pan flange (Y = 25.0, X = 0)
    zero_tick = (
        cq.Workplane("XY")
        .workplane(offset=base_t - 0.5)
        .center(0.0, 24.0)
        .rect(0.8, 2.5)
        .extrude(0.6)
    )
    part = part.cut(zero_tick)

    return part


if __name__ == "__main__":
    part = make_pan_tilt()
    bb = part.val().BoundingBox()
    print(f"pan_tilt valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
