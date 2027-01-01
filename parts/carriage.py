"""Captive dovetail slider carriage housing the gib, pinion, pawl lock, and pan shelf.

Print orientation (sitting flat on XY plane, Z = 0):
- Stands on its +X_c end face (`Z_print = 38.0 - X_c`, so `Z_print = 0` is `X_c = +38.0`
  and `Z_print = 76.0` is `X_c = -38.0`).
- `X_print = Y_wall` (distance out from OSB wall, starting at `CARRIAGE_WALL_GAP = 1.4 mm`).
- `Y_print = Z_wall` (vertical wall height, from `-44.0` to `+38.0 mm`).
- Putting `+X_c` on `Z_print = 0` places the entire front pan-mounting shelf flat on the
  build plate (`Z_print = 0 .. 34.0 mm`), eliminating overhangs across both the dovetail
  channel and the pan shelf!
"""

from __future__ import annotations

import math
import cadquery as cq

import params


def _truncated_teardrop_yz(radius: float, max_dz: float) -> list[tuple[float, float]]:
    """2D hole profile in (Y_print, Z_print_offset) with 45-deg roof truncated at max_dz."""
    pts: list[tuple[float, float]] = []
    steps = 28
    start_ang = math.radians(135.0)
    end_ang = math.radians(405.0)
    for i in range(steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / steps)
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    apex = radius * math.sqrt(2.0)
    if apex <= max_dz:
        pts.append((0.0, apex))
    else:
        half_flat = apex - max_dz
        pts.append((half_flat, max_dz))
        pts.append((-half_flat, max_dz))
    return pts


def make_carriage(**overrides) -> cq.Workplane:
    """Build the captive dovetail carriage with gib pocket, pinion bore, pawl slot, and pan shelf."""
    cfg = {
        "length": params.CARRIAGE_LEN,
        "clear_slide": params.CLEAR_SLIDE,
        "wall_gap": params.CARRIAGE_WALL_GAP,
        "front_x": params.CARRIAGE_FRONT_Y,
        "top_y": params.CARRIAGE_TOP_Z,
        "bot_y": params.CARRIAGE_BOT_Z,
    }
    cfg.update(overrides)

    length = cfg["length"]       # 76.0 mm
    half_len = 0.5 * length      # 38.0 mm (Z_print = half_len - X_c)
    c = cfg["clear_slide"]       # 0.28 mm
    c_diag = c * math.sqrt(2.0)  # 0.396 mm offset along Y for 45-deg flank

    x_back = cfg["wall_gap"]     # 1.4 mm
    x_front = cfg["front_x"]     # 23.0 mm
    y_top = cfg["top_y"]         # +38.0 mm
    y_bot = cfg["bot_y"]         # -44.0 mm

    # Rail reference geometry
    r_half_h = 0.5 * params.RAIL_HEIGHT        # 31.0 mm
    r_neck_half = params.RAIL_NECK_HALF_H      # 23.0 mm
    r_neck_x = params.RAIL_NECK_Y              # 4.0 mm
    r_flare_x = r_neck_x + params.RAIL_DOVE_FLARE  # 12.0 mm
    r_depth = params.RAIL_DEPTH                # 16.0 mm

    # Inner dovetail clearance cavity in (X_print=Y_wall, Y_print=Z_wall):
    # Upper fixed datum jaw offsets rail profile outward by c;
    # Lower jaw opens into the gib pocket (X in [4.2, 11.8], Y down to -35.2).
    x_inner_front = r_depth + c                # 16.28 mm
    y_upper_outer = r_half_h + c               # 31.28 mm
    y_upper_neck = r_neck_half + c_diag        # 23.40 mm (at x = 4.0)
    # Extending 45-deg upper flank from (4.0, 23.40) back to x_back (1.4) or straight horizontal at x <= 4.0:
    y_lower_outer = -(r_half_h + c)            # -31.28 mm
    gib_x_min = 4.2
    gib_x_max = 11.8
    gib_y_floor = -35.2

    saddle_poly = [
        (x_back, y_upper_neck),
        (r_neck_x, y_upper_neck),
        (r_flare_x, y_upper_outer),
        (x_inner_front, y_upper_outer),
        (x_inner_front, y_lower_outer),
        (gib_x_max, y_lower_outer),
        (gib_x_max, gib_y_floor),
        (gib_x_min, gib_y_floor),
        (gib_x_min, -(r_neck_half + 1.2)),
        (x_back, -(r_neck_half + 1.2)),
        (x_back, y_bot),
        (x_front, y_bot),
        (x_front, y_top),
        (x_back, y_top),
    ]

    part = cq.Workplane("XY").polyline(saddle_poly).close().extrude(length)

    # 2. Front horizontal pan-mounting shelf + pawl-screw bridge on Z_print = 0 .. 34.0 mm (X_c in [+4.0, +38.0])
    shelf_z_len = half_len - 4.0               # 34.0 mm (sits directly on Z_print = 0!)
    shelf_x_max = params.PAN_PIVOT_Y + params.PAN_ARC_R + 9.0  # 58.5 mm
    shelf_y_top = params.PAN_SHELF_TOP_Z       # -18.0 mm
    shelf_y_bot = shelf_y_top - params.PAN_SHELF_THICK  # -27.0 mm

    pan_shelf = (
        cq.Workplane("XY")
        .center(0.5 * (x_front - 2.0 + shelf_x_max), 0.5 * (shelf_y_top + shelf_y_bot))
        .rect(shelf_x_max - (x_front - 2.0), params.PAN_SHELF_THICK)
        .extrude(shelf_z_len)
    )
    # Lower gusset rib under pan shelf down to y_bot (-44 .. -27) at Z_print = 0 .. 10 mm and 24 .. 34 mm
    for gz_offset in (0.0, shelf_z_len - 8.0):
        gusset_pts = [
            (x_front - 1.0, y_bot),
            (x_front - 1.0, shelf_y_bot + 1.0),
            (shelf_x_max - 4.0, shelf_y_bot + 1.0),
        ]
        gusset = (
            cq.Workplane("XY")
            .workplane(offset=gz_offset)
            .polyline(gusset_pts)
            .close()
            .extrude(8.0)
        )
        pan_shelf = pan_shelf.union(gusset)
    part = part.union(pan_shelf)

    # 3. Upper front boss for the vertical M4 pawl thumbscrew (Y_wall = 21.5 mm, X_c around PAWL_X = 23.562 mm)
    pawl_z_center = half_len - params.PAWL_X   # 38.0 - 23.562 = 14.438 mm
    pawl_boss_w = params.PAWL_SLOT_WIDTH + 9.0 # 23.2 mm along Z_print -> [2.84, 26.04]
    # Extend from Z_print = 0 up to pawl_z_center + 0.5*pawl_boss_w so it rests flat on Z_print = 0 too!
    pawl_boss_z_top = pawl_z_center + 0.5 * pawl_boss_w  # 26.04 mm
    pawl_boss_x_max = params.PAWL_FRONT_Y_MAX + 2.5      # 29.0 mm
    pawl_boss = (
        cq.Workplane("XY")
        .center(0.5 * (x_front - 2.0 + pawl_boss_x_max), 0.5 * (-17.0 + y_top))
        .rect(pawl_boss_x_max - (x_front - 2.0), y_top - (-17.0))
        .extrude(pawl_boss_z_top)
    )
    part = part.union(pawl_boss)

    # 4. Pinion retaining-washer stand-off boss on front face above pinion bore
    pinion_z_center = half_len - params.PINION_X  # 38.0 - (-19.0) = 57.0 mm
    retain_y = params.PINION_CENTER_Z + params.PINION_RETAIN_R  # -4.625 + 21.3 = +16.675 mm
    # Rim outer face is at Y_wall = 6.5 + 20.5 = 27.0 mm -> make boss reach Y_wall = 27.35 mm (0.35 mm axial play)
    retain_x_max = 27.35
    # Give boss a 45-deg lower support ramp in Z_print so it has 0 overhang at Z_print = 57 - 4!
    boss_r = 3.8
    boss_dx = retain_x_max - x_front  # 4.35 mm
    retain_profile_xz = [
        (x_front - 1.0, pinion_z_center - boss_r - boss_dx),
        (x_front, pinion_z_center - boss_r - boss_dx),
        (retain_x_max, pinion_z_center - boss_r),
        (retain_x_max, pinion_z_center + boss_r),
        (x_front - 1.0, pinion_z_center + boss_r),
    ]
    # Note: normal=(0, -1, 0) with xDir=(1, 0, 0) gives yDir = normal x xDir = (0, 0, +1) = +Z_print,
    # and extrude(+2*boss_r) extrudes in -Y_print from retain_y + boss_r down to retain_y - boss_r.
    xz_plane = cq.Plane(origin=(0.0, retain_y + boss_r, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
    retain_boss_clean = (
        cq.Workplane(xz_plane)
        .polyline(retain_profile_xz)
        .close()
        .extrude(2.0 * boss_r)
    )
    part = part.union(retain_boss_clean)

    # 5. Cut Ø 31.0 mm horizontal pinion bore at (Y_print = PINION_CENTER_Z, Z_print = pinion_z_center)
    pinion_bore_r = 0.5 * params.PINION_BORE_D  # 15.5 mm
    max_dz_to_end = length - pinion_z_center - 3.0  # 16.0 mm (keeps 3.0 mm solid end wall at Z_print = 76)
    pinion_td = _truncated_teardrop_yz(pinion_bore_r, max_dz=max_dz_to_end)
    pinion_shifted = [(params.PINION_CENTER_Z + py, pinion_z_center + pz) for py, pz in pinion_td]
    pinion_cut = (
        cq.Workplane("YZ")
        .workplane(offset=0.0)
        .polyline(pinion_shifted)
        .close()
        .extrude(x_front + 5.0)
    )
    part = part.cut(pinion_cut)

    # Cut M3 heat-set insert pocket + coaxial screw-tip relief bore into pinion retaining boss (along -X)
    retain_insert = (
        cq.Workplane("YZ")
        .workplane(offset=retain_x_max + 0.2)
        .center(retain_y, pinion_z_center)
        .circle(0.5 * params.M3_INSERT_D)
        .extrude(-(params.M3_INSERT_DEPTH + 0.2))
    )
    retain_screw_relief = (
        cq.Workplane("YZ")
        .workplane(offset=retain_x_max + 0.2)
        .center(retain_y, pinion_z_center)
        .circle(0.5 * params.M3_CLEAR_D)
        .extrude(-(9.5 + 0.2))
    )
    part = part.cut(retain_insert).cut(retain_screw_relief)

    # 6. Cut guided vertical pocket for `rack_lock.py` at Z_print = pawl_z_center
    # Pawl occupies X_print (Y_wall) in [6.3, 26.8], Y_print (Z_wall) in [-20.0, +23.5] (1.0 mm clear above +22.5 unlocked nose),
    # Z_print in [pawl_z_center - 7.1, pawl_z_center + 7.1]; leaves 14.5 mm solid top bridge (Z = +23.5..+38.0) for M4x8 insert.
    half_slot = 0.5 * params.PAWL_SLOT_WIDTH  # 7.10 mm
    pawl_top = params.PAWL_POCKET_TOP_Z       # +23.5 mm
    pawl_pocket = (
        cq.Workplane("XY")
        .workplane(offset=pawl_z_center - half_slot)
        .center(0.5 * (6.2 + (params.PAWL_FRONT_Y_MAX + 0.35)), 0.5 * (-20.0 + pawl_top))
        .rect((params.PAWL_FRONT_Y_MAX + 0.35) - 6.2, pawl_top - (-20.0))
        .extrude(params.PAWL_SLOT_WIDTH)
    )
    part = part.cut(pawl_pocket)

    # Vertical M4 thumbscrew hole + M4 heat-set insert pocket through top bridge at X_print = PAWL_SCREW_Y (21.5 mm)
    # Axis is along Y_print (Z_wall) from Y = +23.5 up to y_top (+38.0)!
    xz_top_plane = cq.Plane(origin=(0.0, y_top + 0.2, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
    pawl_screw_thru = (
        cq.Workplane(xz_top_plane)
        .center(params.PAWL_SCREW_Y, pawl_z_center)
        .circle(0.5 * params.M4_CLEAR_D)
        .extrude(y_top - (pawl_top - 1.5))
    )
    pawl_screw_insert = (
        cq.Workplane(xz_top_plane)
        .center(params.PAWL_SCREW_Y, pawl_z_center)
        .circle(0.5 * params.M4_INSERT_D)
        .extrude(params.M4_INSERT_DEPTH + 0.2)
    )
    part = part.cut(pawl_screw_thru).cut(pawl_screw_insert)

    # 7. Cut 3 x M3 gib preload screw holes + M3 heat-set insert pockets from bottom jaw (Y_print = y_bot -> gib_y_floor)
    # Note: normal=(0, +1, 0) with xDir=(1, 0, 0) has yDir = (0, 0, -1) = -Z_print, so pass -zp!
    xz_bot_plane = cq.Plane(origin=(0.0, y_bot - 0.2, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, 1.0, 0.0))
    gib_center_x = 0.5 * (gib_x_min + gib_x_max)  # 8.0 mm
    for x_c_gib in (-24.0, 0.0, 24.0):
        zp = half_len - x_c_gib
        gib_thru = (
            cq.Workplane(xz_bot_plane)
            .center(gib_center_x, -zp)
            .circle(0.5 * params.M3_CLEAR_D)
            .extrude(gib_y_floor - y_bot + 1.0)
        )
        gib_ins = (
            cq.Workplane(xz_bot_plane)
            .center(gib_center_x, -zp)
            .circle(0.5 * params.M3_INSERT_D)
            .extrude(params.M3_INSERT_DEPTH + 0.2)
        )
        part = part.cut(gib_thru).cut(gib_ins)

    # 8. Cut 2 x M4 heat-set insert pockets into top of pan shelf (Y_print = shelf_y_top = -18.0 mm)
    pan_zp = half_len - params.PAN_PIVOT_X  # 38.0 - 21.0 = 17.0 mm (centered on 0..34 shelf!)
    xz_shelf_plane = cq.Plane(origin=(0.0, shelf_y_top + 0.2, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
    for px in (params.PAN_PIVOT_Y, params.PAN_PIVOT_Y + params.PAN_ARC_R):
        pan_ins = (
            cq.Workplane(xz_shelf_plane)
            .center(px, pan_zp)
            .circle(0.5 * params.M4_INSERT_D)
            .extrude(params.M4_INSERT_DEPTH + 0.2)
        )
        part = part.cut(pan_ins)

    # 9. Cut USB 3.0 zip-tie strain-relief pass-through slot in the lower front jaw skirt
    cable_slot = (
        cq.Workplane("XY")
        .workplane(offset=half_len - (-24.0) - 2.5)
        .center(x_front - 3.2, y_bot + 4.5)
        .rect(2.6, 4.5)
        .extrude(5.0)
    )
    # Connect slot out through front face with two zip-tie entry windows
    for dz_win in (-3.5, 3.5):
        tie_entry = (
            cq.Workplane("XY")
            .workplane(offset=half_len - (-24.0) + dz_win - 1.2)
            .center(x_front - 1.5, y_bot + 4.5)
            .rect(4.0, 4.5)
            .extrude(2.4)
        )
        part = part.cut(tie_entry)
    part = part.cut(cable_slot)

    # Mirror X (-Y_wall) so the print frame (-Y_wall, +Z_wall, half_len - X_c) is right-handed
    # (det = +1) while keeping Z_print = 0..length completely unchanged on the build plate.
    return part.mirror("YZ")


if __name__ == "__main__":
    part = make_carriage()
    bb = part.val().BoundingBox()
    print(f"carriage valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
