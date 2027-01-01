"""3-tooth 20-degree rack-engaging locking pawl and press-fit M4 thumbscrew cap.

`make_rack_lock()` print orientation (sitting flat on XY plane, Z = 0):
- Back face (Y_wall = 6.5 mm) lies flat on Z = 0.
- Z = 0.0 .. 9.0:   full pawl guide block + 3 downward-pointing (-Y_print) 20-deg rack teeth
                    (tooth profile lies in XY plane, 0 overhangs; top at Y_print = +15.0 mm so
                    unlocked +4.5 mm lift stays 0.5 mm below the rail's +20.0 mm upper beam).
- Z = 9.0 .. 20.0:  forward nose stepping inward at the bottom (Y_print >= -14.0 mm) and ramping
                    at exact 45 deg from Y_print = +15.0 (Z = 9.5, Y_wall = 16.0) up to +18.0 mm
                    (Z = 12.5..20.0) in front of the rail, housing a 9.0 mm wide open-front T-slot
                    at Z_print = 15.0 mm (Y_wall = 21.5 mm) for a captured M4 hex nut fixed on the
                    bottom tip of a fully-threaded M4 x 30 mm SHCS.
"""

from __future__ import annotations

import math
import cadquery as cq

import params


def make_rack_lock(**overrides) -> cq.Workplane:
    """Build the 3-tooth zero-backlash rack locking pawl with captive M4-nut T-slot."""
    cfg = {
        "num_teeth": params.PAWL_TEETH,
        "module": params.GEAR_MODULE,
        "pressure_angle_deg": params.PRESSURE_ANGLE_DEG,
        "backlash": params.PAWL_BACKLASH,
        "width": params.PAWL_WIDTH,
        "gear_face_w": params.PINION_FACE_WIDTH,
        "nose_total_h": params.PAWL_FRONT_Y_MAX - params.PAWL_GEAR_Y_MIN,  # 20.0 mm
        "pitch_y": params.RACK_PITCH_Z,                  # -18.125 mm
        "rear_top_y": params.PAWL_REAR_TOP_Z_LOCKED,     # +15.0 mm (clears rail upper beam at +4.5 mm lift)
        "top_y": params.PAWL_TOP_Z_LOCKED,               # +18.0 mm (forward nose top for M4 x 30 mm SHCS)
        "screw_z": params.PAWL_SCREW_Y - params.PAWL_GEAR_Y_MIN,  # 15.0 mm
        "shank_neck_h": params.PAWL_SHANK_NECK_H,        # 2.8 mm
        "nut_pocket_w": params.PAWL_NUT_POCKET_W,        # 9.0 mm (free spin for 8.08 mm AC M4 hex nut)
        "nut_pocket_h": params.PAWL_NUT_POCKET_H,        # 4.6 mm
    }
    cfg.update(overrides)

    m = cfg["module"]
    pitch = math.pi * m
    alpha = math.radians(cfg["pressure_angle_deg"])
    tan_a = math.tan(alpha)

    half_w = 0.5 * cfg["width"]  # 6.90 mm
    pitch_y = cfg["pitch_y"]     # -18.125 mm
    rear_top_y = cfg["rear_top_y"]  # +15.0 mm
    top_y = cfg["top_y"]         # +18.0 mm

    # Pawl teeth point in -Y (down into rack spaces):
    # Pawl root (valley between pawl teeth) sits at pitch_y + 1.25*m = -16.250 mm (0.375 mm above rack tips -16.625)
    # Pawl tip (crest pointing down) sits at pitch_y - 0.90*m = -19.475 mm (0.525 mm above rack root -20.000)
    h_tip = 0.90 * m
    h_valley = 1.25 * m
    y_valley = pitch_y + h_valley  # -16.250 mm
    y_tip = pitch_y - h_tip        # -19.475 mm

    w_pitch = 0.25 * pitch - 0.5 * cfg["backlash"]
    w_tip = w_pitch - h_tip * tan_a
    w_valley = w_pitch + h_valley * tan_a

    n_teeth = int(cfg["num_teeth"])
    # Teeth centered at (-1, 0, +1) * pitch for n_teeth = 3 -> exact rack space alignment
    pts: list[tuple[float, float]] = [(-half_w, rear_top_y), (-half_w, y_valley)]
    for i in range(n_teeth):
        xc = (i - 0.5 * (n_teeth - 1)) * pitch
        pts.append((xc - w_valley, y_valley))
        pts.append((xc - w_tip, y_tip))
        pts.append((xc + w_tip, y_tip))
        pts.append((xc + w_valley, y_valley))
    pts.append((half_w, y_valley))
    pts.append((half_w, rear_top_y))

    # 1. Rear toothed section (Z = 0 .. 9.0 mm)
    rear = cq.Workplane("XY").polyline(pts).close().extrude(cfg["gear_face_w"])

    # 2. Forward nose section (Z = 9.0 .. 20.0 mm), stepping inward at bottom (Y >= -14.0 mm) and
    # ramping outward at exact 45 deg from (Z=9.5, Y=15.0) to (Z=12.5, Y=18.0) -> 0 overhangs > 45 deg!
    nose_bot_y = -14.0
    z_gear = cfg["gear_face_w"]      # 9.0 mm
    z_ramp_start = z_gear + 0.5      # 9.5 mm (Y_wall = 16.0 mm, flush with rail front face)
    z_ramp_end = z_ramp_start + (top_y - rear_top_y)  # 12.5 mm (exact 45-deg ramp)
    z_front = cfg["nose_total_h"]    # 20.0 mm

    nose_profile_yz = [
        (nose_bot_y, z_gear),
        (rear_top_y, z_gear),
        (rear_top_y, z_ramp_start),
        (top_y, z_ramp_end),
        (top_y, z_front),
        (nose_bot_y, z_front),
    ]
    nose = (
        cq.Workplane("YZ")
        .workplane(offset=-half_w)
        .polyline(nose_profile_yz)
        .close()
        .extrude(cfg["width"])
    )
    pawl = rear.union(nose)

    # 3. Cut open-front captive T-slot at top of forward nose for a captured M4 hex nut on the screw tip
    # Screw axis runs along Y (vertical in mounted coords) at X = 0, Z = screw_z (15.0 mm).
    # Slot opens toward +Z (front face Z = 20.0 mm) so the pawl slides straight onto the hanging screw + nut
    # from the back of the carriage before sliding the carriage onto the rail.
    screw_z = cfg["screw_z"]
    shank_slot_w = params.M4_CLEAR_D + 0.3   # 4.7 mm
    shank_neck_h = cfg["shank_neck_h"]       # 2.8 mm -> Y in [15.2, 18.0]
    head_pocket_w = cfg["nut_pocket_w"]      # 9.0 mm (free spin for 8.08 mm AC M4 hex nut)
    head_pocket_h = cfg["nut_pocket_h"]      # 4.6 mm -> Y in [10.6, 15.2]

    z_shank_min = screw_z - 0.5 * shank_slot_w
    z_shank_len = cfg["nose_total_h"] - z_shank_min + 0.5
    shank_cut = (
        cq.Workplane("XY")
        .workplane(offset=z_shank_min)
        .center(0.0, top_y - 0.5 * shank_neck_h + 0.1)
        .rect(shank_slot_w, shank_neck_h + 0.2)
        .extrude(z_shank_len)
    )

    z_head_min = screw_z - 0.5 * head_pocket_w
    z_head_len = cfg["nose_total_h"] - z_head_min + 0.5
    head_cy = top_y - shank_neck_h - 0.5 * head_pocket_h
    head_cut = (
        cq.Workplane("XY")
        .workplane(offset=z_head_min)
        .center(0.0, head_cy)
        .rect(head_pocket_w, head_pocket_h)
        .extrude(z_head_len)
    )

    return pawl.cut(shank_cut).cut(head_cut)


def make_lock_thumb_cap(**overrides) -> cq.Workplane:
    """Build a press-fit knurled knob cap for an M4 socket-head cap screw (sits on Z = 0)."""
    cfg = {
        "outer_d": params.LOCK_THUMB_CAP_D,
        "height": params.LOCK_THUMB_CAP_H,
        "m4_head_press_d": 7.05,  # snug press fit onto standard Ø 7.0 mm M4 SHCS head
        "m4_head_depth": 4.2,
        "m4_clear_d": params.M4_CLEAR_D,
        "flute_count": 10,
        "flute_r": 1.6,
    }
    cfg.update(overrides)

    r_out = 0.5 * cfg["outer_d"]
    h = cfg["height"]
    cap = cq.Workplane("XY").circle(r_out).extrude(h)

    # Through hole for M4 hex key access / bolt shank + top press-fit pocket for M4 SHCS head
    thru = cq.Workplane("XY").circle(0.5 * cfg["m4_clear_d"]).extrude(h + 0.5)
    head_pocket = (
        cq.Workplane("XY")
        .workplane(offset=h - cfg["m4_head_depth"])
        .circle(0.5 * cfg["m4_head_press_d"])
        .extrude(cfg["m4_head_depth"] + 0.5)
    )
    cap = cap.cut(thru).cut(head_pocket)

    n_flutes = int(cfg["flute_count"])
    flute_r = cfg["flute_r"]
    fc_r = r_out + 0.45 * flute_r
    pts = [
        (fc_r * math.cos(2.0 * math.pi * i / n_flutes), fc_r * math.sin(2.0 * math.pi * i / n_flutes))
        for i in range(n_flutes)
    ]
    flutes = cq.Workplane("XY").pushPoints(pts).circle(flute_r).extrude(h)
    return cap.cut(flutes)


if __name__ == "__main__":
    p = make_rack_lock()
    bb = p.val().BoundingBox()
    print(f"rack_lock valid={p.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(p)
    except ImportError:
        pass
