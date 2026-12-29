"""Direct 1/4"-20 camera cradle with fixed 90-degree left roll and anti-twist rails.

Print orientation (sitting flat on XY plane, Z = 0):
- Outer right-hand cheek face (`+X_wall` outer face) lies 100% flat on `Z = 0`!
- In print coords:
  - `(0, 0)` = tilt pivot center (`X_print` = forward along optical axis `+Y_wall`;
    `Y_print` = vertical `+Z_wall`; `+Z_print` = inward toward camera `-X_wall`!).
  - `Z_print = 0.0 .. 5.5 mm`: main `5.5 mm` side plate containing:
    - Rear tilt ear (`X_print = 0, Y_print = 0` pivot hole + `R = 16.0 mm`, `+/-15 deg`
      curved tilt-lock arc slot below at `Y_print = -16.0 mm`).
    - Forward camera bracket seat (`X_print = +39.0, Y_print = -3.5`) with Ø 6.8 mm
      1/4"-20 clearance hole (sized so a 3/8" bolt or D-ring camera thumbscrew engages
      ~4.0-4.5 mm into Uneekor's brass 1/4"-20 insert without bottoming out).
  - `Z_print = 5.5 .. 14.7 mm`: upper and lower anti-twist register rails spaced
    `29.60 mm` apart (`29.0 mm` camera cube + `0.30 mm/side` clearance), reaching past
    the `6.0 mm` Uneekor bracket to positively lock the 29x29 mm camera housing at an
    exact 90-degree portrait roll, while stopping 6.0 mm behind the camera front face
    (100% clear of the 165-deg fisheye FOV cone) and leaving the entire rear panel
    open for the right-angle Micro-USB 3.0 plug, PWR connector, and status LED.
"""

from __future__ import annotations

import cadquery as cq

import params
from parts.pan_tilt import make_curved_slot_solid


def make_camera_cradle(**overrides) -> cq.Workplane:
    """Build the direct 1/4"-20 portrait camera cradle."""
    cfg = {
        "max_deg": params.PAN_TILT_MAX_DEG,
        "wall_thick": params.CRADLE_WALL_THICK,
        "tilt_arc_r": params.TILT_ARC_R,
        "cam_dx": params.CAM_BOLT_DY_FROM_TILT,
        "cam_dy": params.CAM_BOLT_DZ_FROM_TILT,
        "cam_body_w": params.CAM_BODY_W,
        "cam_body_l": params.CAM_BODY_L,
        "bracket_t": params.CAM_BRACKET_T,
        "lip_reach": params.CRADLE_LIP_HEIGHT,
        "lip_clear": params.CRADLE_LIP_CLEAR,
        "front_setback": params.CRADLE_FRONT_SETBACK,
        "bolt_clear_d": params.CAM_BOLT_CLEAR_D,
        "m4_pivot_d": params.M4_PIVOT_D,
        "m4_clear_d": params.M4_CLEAR_D,
    }
    cfg.update(overrides)

    plate_t = cfg["wall_thick"]         # 5.5 mm
    tilt_r = cfg["tilt_arc_r"]          # 16.0 mm
    cam_x = cfg["cam_dx"]               # +39.0 mm forward from tilt pivot
    cam_y = cfg["cam_dy"]               # -3.5 mm vertical offset from tilt pivot

    # Camera cube bounds in print XY (X_print = Y_wall_offset, Y_print = Z_wall_offset):
    half_cam_h = 0.5 * cfg["cam_body_w"] + cfg["lip_clear"]  # 14.5 + 0.30 = 14.80 mm
    lip_thick = 3.2
    y_plate_top = cam_y + half_cam_h + lip_thick             # -3.5 + 14.8 + 3.2 = +14.50 mm
    y_plate_bot_cam = cam_y - half_cam_h - lip_thick         # -3.5 - 14.8 - 3.2 = -21.50 mm

    cam_front_x = cam_x + 0.5 * cfg["cam_body_l"]            # 39.0 + 15.0 = 54.0 mm
    cam_rear_x = cam_x - 0.5 * cfg["cam_body_l"]             # 39.0 - 15.0 = 24.0 mm
    plate_front_x = cam_front_x - cfg["front_setback"]       # 54.0 - 6.0 = 48.0 mm (behind front face!)

    # 1. Main 5.5 mm flat cheek plate (Z = 0 .. plate_t)
    # Rear tilt ear spans around (0, 0) and (0, -16.0) with R_ear = 6.5 mm -> Y_min = -22.5 mm (> -23.5 pan base!)
    ear_top = cq.Workplane("XY").center(0.0, 0.0).circle(7.2).extrude(plate_t)
    ear_bot = cq.Workplane("XY").center(0.0, -tilt_r).circle(6.5).extrude(plate_t)

    arm_poly = [
        (-7.2, 0.0),
        (-6.5, -tilt_r),
        (0.0, -tilt_r - 6.5),
        (cam_rear_x + 2.0, y_plate_bot_cam),
        (plate_front_x, y_plate_bot_cam),
        (plate_front_x, y_plate_top),
        (cam_rear_x + 2.0, y_plate_top),
        (0.0, 7.2),
    ]
    arm_plate = cq.Workplane("XY").polyline(arm_poly).close().extrude(plate_t)
    part = ear_top.union(ear_bot).union(arm_plate)

    # 2. Anti-twist top & bottom register rails rising from Z = plate_t up to plate_t + bracket_t + lip_reach
    # Spans X in [cam_rear_x + 3.0, plate_front_x] = [27.0, 48.0] (21 mm engagement length,
    # completely clear of pan_tilt cheek at X <= 8.0 and 6 mm behind camera front face!)
    lip_x_min = cam_rear_x + 3.0
    lip_len = plate_front_x - lip_x_min
    lip_cx = 0.5 * (lip_x_min + plate_front_x)
    lip_h_z = cfg["bracket_t"] + cfg["lip_reach"]  # 6.0 + 3.2 = 9.2 mm -> Z_top = 14.7 mm

    for sign_y in (-1.0, 1.0):
        lip_cy = cam_y + sign_y * (half_cam_h + 0.5 * lip_thick)
        lip = (
            cq.Workplane("XY")
            .workplane(offset=plate_t)
            .center(lip_cx, lip_cy)
            .rect(lip_len, lip_thick)
            .extrude(lip_h_z)
        )
        part = part.union(lip)

    # 3. Stiffening longitudinal rib along outer Z = 0? Keep Z = 0 100% flat for bed adhesion!
    # Instead add a sleek Z = plate_t .. plate_t + 3.0 mm rib along the middle of the neck (X in [10.5, 22.5]),
    # clearing both pan_tilt cheek (X <= 8.0) and camera rear face (X >= 24.0)!
    neck_rib = (
        cq.Workplane("XY")
        .workplane(offset=plate_t)
        .center(16.5, -5.0)
        .rect(10.0, 14.0)
        .extrude(3.0)
    )
    part = part.union(neck_rib)

    # 4. Cut tilt pivot hole at (0, 0) and curved +/-15 deg tilt-lock slot at R = 16.0 mm (-Y = -90 deg / 270 deg)
    tilt_pivot_cut = cq.Workplane("XY").circle(0.5 * cfg["m4_pivot_d"]).extrude(plate_t + 1.0)
    tilt_slot_cut = make_curved_slot_solid(
        radius=tilt_r,
        center_angle_deg=270.0,
        half_span_deg=cfg["max_deg"],
        slot_width=cfg["m4_clear_d"],
        height=plate_t + 1.0,
    )
    part = part.cut(tilt_pivot_cut).cut(tilt_slot_cut)

    # 5. Cut Ø 6.8 mm 1/4"-20 camera mounting bolt clearance hole at (cam_x, cam_y)
    cam_bolt_cut = (
        cq.Workplane("XY")
        .center(cam_x, cam_y)
        .circle(0.5 * cfg["bolt_clear_d"])
        .extrude(plate_t + 1.0)
    )
    part = part.cut(cam_bolt_cut)

    # 6. Cut USB 3.0 cable zip-tie strain-relief slot in the lower rear neck (X = 16.0, Y = -17.5)
    tie_slot = (
        cq.Workplane("XY")
        .center(16.0, -17.5)
        .rect(5.5, 2.6)
        .extrude(plate_t + 1.0)
    )
    part = part.cut(tie_slot)

    # Mirror X (-Y_tilt) so the print frame (-Y_tilt, +Z_tilt, outer_x - X_local) is right-handed
    # (det = +1) while keeping the flat outer cheek face on Z_print = 0.
    return part.mirror("YZ")


if __name__ == "__main__":
    part = make_camera_cradle()
    bb = part.val().BoundingBox()
    print(f"camera_cradle valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
