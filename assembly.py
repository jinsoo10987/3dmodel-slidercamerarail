"""Mounted 3D assembly of the Side (Face-On) Wall-Mounted Camera Slider Rail.

Wall coordinate frame:
- X: horizontal travel axis along the OSB wall (`0` = rail midpoint).
- Y: outward normal from the OSB wall (`Y = 0` = OSB wall surface; `+Y` points toward golfer).
- Z: vertical up (`Z = 0` = rail horizontal centerline, ~1.10 m / 3.6 ft off floor).

Every part is built in its support-free print orientation (`Z = 0` on bed) and placed
into the mounted wall frame using pure rigid rotations (`det = +1`) and translations.
"""

from __future__ import annotations

import math
import cadquery as cq

import params
from parts.rail import make_rail
from parts.end_stop import make_end_stop
from parts.carriage import make_carriage
from parts.gib import make_gib
from parts.pinion_knob import make_pinion_knob
from parts.rack_lock import make_rack_lock, make_lock_thumb_cap
from parts.pan_tilt import make_pan_tilt
from parts.camera_cradle import make_camera_cradle
from parts.table_clamp import (
    make_table_clamp,
    make_clamp_knob,
    make_clamp_swivel_pad,
    make_clamp_pad,
)
from parts.riser import make_riser


def _place_on_camera_head(
    wp: cq.Workplane,
    slide_x: float,
    pan_deg: float,
    tilt_deg: float,
) -> cq.Workplane:
    """Transform a solid from tilt-pivot-local (X_local, Y_tilt, Z_tilt) into wall coords."""
    pt_z_local = params.TILT_PIVOT_Z - params.PAN_SHELF_TOP_Z
    return (
        wp.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), tilt_deg)
        .translate((0.0, params.TILT_PIVOT_DY, pt_z_local))
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), pan_deg)
        .translate((slide_x + params.PAN_PIVOT_X, params.PAN_PIVOT_Y, params.PAN_SHELF_TOP_Z))
    )


def _get_slider_and_head_parts(
    slide_x: float = 0.0,
    pan_deg: float = 0.0,
    tilt_deg: float = 0.0,
    locked: bool = True,
    num_teeth: int = params.WALL_RAIL_TEETH,
    rail_key: str = "rail_wall",
    dual_bolt_ends: bool = False,
) -> dict[str, cq.Workplane]:
    """Build the shared rail, end stops, carriage, gib, pinion, lock, pan/tilt, and cradle."""
    rail_len = num_teeth * params.RACK_PITCH
    half_rail = 0.5 * rail_len
    half_carr = 0.5 * params.CARRIAGE_LEN

    # 1. Rail: (X_p, Y_p, Z_p) -> (-X_p, +Z_p, +Y_p)
    rail = (
        make_rail(num_teeth=num_teeth, dual_bolt_ends=dual_bolt_ends)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 180.0)
    )

    # 2. Left & right end stops (identical single part rotated 180 deg around Y_wall for +X end)
    es_base = (
        make_end_stop()
        .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)
    )
    end_stop_left = es_base.translate((-half_rail - params.END_STOP_THICK, 0.0, 0.0))
    end_stop_right = (
        es_base.rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 180.0)
        .translate((half_rail + params.END_STOP_THICK, 0.0, 0.0))
    )

    # 3. Carriage: (-Y_w, +Z_w, half_carr - X_c) -> (slide_x + X_c, +Y_w, +Z_w)
    carriage = (
        make_carriage()
        .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), -90.0)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)
        .translate((half_carr + slide_x, 0.0, 0.0))
    )

    # 4. Gib: sits in lower carriage jaw with 0.25 mm nominal running clearance to 45-deg flank
    gib = make_gib().translate((slide_x, 8.0, -34.75))

    # 5. Pinion knob: kinematically synchronized with rack tooth spaces at any slide_x
    pinion_x_wall = slide_x + params.PINION_X
    spaces_from_left = (pinion_x_wall - (-half_rail)) / params.RACK_PITCH
    roll_deg = math.degrees((spaces_from_left % 1.0) * params.RACK_PITCH / params.PINION_PITCH_R)
    pinion_knob = (
        make_pinion_knob()
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 90.0 + roll_deg)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), -90.0)
        .translate((pinion_x_wall, params.PINION_GEAR_Y_MIN, params.PINION_CENTER_Z))
    )

    # 6. Rack lock pawl & flush-bottom M4x30 thumbscrew cap (open Ø 7.05 x 3.5 mm pocket faces DOWN;
    # 0.5 mm proud SHCS head sits ~0.45 mm clear above carriage top -> cap bottom at +38.95 mm locked)
    lift_z = 0.0 if locked else params.PAWL_LIFT_TRAVEL
    rack_lock = (
        make_rack_lock()
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 180.0)
        .translate((slide_x + params.PAWL_X, params.PAWL_GEAR_Y_MIN, lift_z))
    )
    lock_thumb_cap = (
        make_lock_thumb_cap()
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0)
        .translate(
            (
                slide_x + params.PAWL_X,
                params.PAWL_SCREW_Y,
                params.CARRIAGE_TOP_Z + 0.95 + lift_z + params.LOCK_THUMB_CAP_H,
            )
        )
    )

    # 7. Pan/tilt L-knuckle
    pan_tilt = (
        make_pan_tilt()
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), pan_deg)
        .translate((slide_x + params.PAN_PIVOT_X, params.PAN_PIVOT_Y, params.PAN_SHELF_TOP_Z))
    )

    # 8. Camera cradle: (-Y_tilt, +Z_tilt, outer_x - X_local) -> tilt-local -> pan -> wall
    cradle_tilt_local = (
        make_camera_cradle()
        .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), -90.0)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)
        .translate((params.CRADLE_INNER_DX + params.CRADLE_WALL_THICK, 0.0, 0.0))
    )
    camera_cradle = _place_on_camera_head(cradle_tilt_local, slide_x, pan_deg, tilt_deg)

    return {
        rail_key: rail,
        "end_stop_left": end_stop_left,
        "end_stop_right": end_stop_right,
        "carriage": carriage,
        "gib": gib,
        "pinion_knob": pinion_knob,
        "rack_lock": rack_lock,
        "lock_thumb_cap": lock_thumb_cap,
        "pan_tilt": pan_tilt,
        "camera_cradle": camera_cradle,
    }


def get_wall_mounted_parts(
    slide_x: float = 0.0,
    pan_deg: float = 0.0,
    tilt_deg: float = 0.0,
    locked: bool = True,
    num_teeth: int = params.WALL_RAIL_TEETH,
) -> dict[str, cq.Workplane]:
    """Return all printed parts transformed into their mounted wall positions."""
    return _get_slider_and_head_parts(
        slide_x=slide_x,
        pan_deg=pan_deg,
        tilt_deg=tilt_deg,
        locked=locked,
        num_teeth=num_teeth,
        rail_key="rail_wall",
        dual_bolt_ends=False,
    )


def get_table_mounted_parts(
    slide_x: float = 0.0,
    pan_deg: float = 0.0,
    tilt_deg: float = 0.0,
    table_thickness: float = 2.0 * params.IN,
    locked: bool = True,
    rail_height: float = params.TABLE_RISER_DEFAULT_Z,
) -> dict[str, cq.Workplane]:
    """Return all printed parts for the Rear (DTL) dual-clamp table slider in table coords.

    Tabletop top surface is at `Z = 0`, front edge at `Y = 0` (table extends into `-Y`).
    Supports both drop-down (`rail_height < -55 mm`) and flip-up (`rail_height >= -55 mm`)
    configurations covering `-245 mm` to `+185 mm` continuously.
    """
    slider_parts = _get_slider_and_head_parts(
        slide_x=slide_x,
        pan_deg=pan_deg,
        tilt_deg=tilt_deg,
        locked=locked,
        num_teeth=params.TABLE_RAIL_TEETH,
        rail_key="rail_table",
        dual_bolt_ends=True,
    )
    rail_offset = (0.0, params.RISER_RAIL_BACK_Y, rail_height)
    mounted: dict[str, cq.Workplane] = {
        name: wp.translate(rail_offset) for name, wp in slider_parts.items()
    }

    # Build base oriented clamp, pad, swivel foot, knob, and reversible riser centered at X = 0
    clamp_base = (
        make_table_clamp()
        .translate((0.0, 0.0, -0.5 * params.CLAMP_WIDTH))
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 90.0)
    )
    top_pad_base = (
        make_clamp_pad()
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 90.0)
        .translate((0.0, -27.0, 0.0))
    )
    swivel_base = (
        make_clamp_swivel_pad()
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0)
        .translate((0.0, params.CLAMP_SCREW_Y, -table_thickness))
    )
    knob_base = (
        make_clamp_knob()
        .translate((0.0, params.CLAMP_SCREW_Y, -params.CLAMP_JAW_OPENING - params.CLAMP_BOT_JAW_T - params.CLAMP_KNOB_H - 4.0))
    )

    # Reversible slotted riser mounted onto front spine face (Y = +23.5 mm)
    if rail_height < -55.0:
        # Drop-down mode: rail head at bottom, bar extends upward across spine
        riser_base = (
            make_riser()
            .translate((0.0, 0.0, -0.5 * params.RISER_WIDTH))
            .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), -90.0)
            .translate((0.0, params.CLAMP_SPINE_OUT_Y, rail_height - params.RISER_RAIL_CENTER_L))
        )
        active_zs = (-72.0, -38.0) if rail_height <= -91.0 else (-38.0, 2.0)
    else:
        # Flip-up mode: rail head at top, bar extends downward across spine
        riser_base = (
            make_riser()
            .translate((0.0, 0.0, -0.5 * params.RISER_WIDTH))
            .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
            .translate((0.0, params.CLAMP_SPINE_OUT_Y, rail_height + params.RISER_RAIL_CENTER_L))
        )
        active_zs = (-38.0, 2.0) if rail_height >= 21.0 else (-72.0, -38.0)

    # Rotate +90 around X so the open M4 head pocket (Z_p=12) faces -Y_table toward the riser slot;
    # sits at Y = 36.8 .. 48.8 mm (0.3 mm clear of riser front face, 2.7 mm clear behind rail_table at 51.5 mm).
    lock_cap_y = params.CLAMP_SPINE_OUT_Y + params.RISER_BAR_T + params.LOCK_THUMB_CAP_H + 0.3
    height_cap_base = make_lock_thumb_cap().rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)

    for side, cx in (("left", -params.RISER_OUTER_X), ("right", params.RISER_OUTER_X)):
        mounted[f"table_clamp_{side}"] = clamp_base.translate((cx, 0.0, 0.0))
        mounted[f"clamp_pad_{side}"] = top_pad_base.translate((cx, 0.0, 0.0))
        mounted[f"clamp_swivel_{side}"] = swivel_base.translate((cx, 0.0, 0.0))
        mounted[f"clamp_knob_{side}"] = knob_base.translate((cx, 0.0, 0.0))
        mounted[f"riser_{side}"] = riser_base.translate((cx, 0.0, 0.0))
        for idx, z_ins in enumerate(active_zs):
            mounted[f"riser_lock_cap_{side}_{idx}"] = height_cap_base.translate((cx, lock_cap_y, z_ins))

    return mounted


def get_camera_reference_solids(
    slide_x: float = 0.0,
    pan_deg: float = 0.0,
    tilt_deg: float = 0.0,
    fov_cone_length: float = 220.0,
) -> dict[str, cq.Workplane]:
    """Build reference envelopes for the Swing Optix camera, fisheye lens, USB clearance, and 165-deg FOV cone."""
    # In tilt-pivot-local coords:
    # Cradle inner face is at X_local = CRADLE_INNER_DX (+11.0 mm).
    # Uneekor 6 mm bracket occupies X_local in [+5.0, +11.0], centered at (Y_tilt = CAM_BOLT_DY_FROM_TILT, Z_tilt = CAM_BOLT_DZ_FROM_TILT).
    x_cradle_inner = params.CRADLE_INNER_DX
    x_bracket_cx = x_cradle_inner - 0.5 * params.CAM_BRACKET_T
    x_cam_cx = x_cradle_inner - params.CAM_BRACKET_T - 0.5 * params.CAM_BODY_W
    y_cam_cy = params.CAM_BOLT_DY_FROM_TILT
    z_cam_cz = params.CAM_BOLT_DZ_FROM_TILT

    bracket = (
        cq.Workplane("XY")
        .workplane(offset=z_cam_cz - 0.5 * params.CAM_BRACKET_W)
        .center(x_bracket_cx, y_cam_cy)
        .rect(params.CAM_BRACKET_T, params.CAM_BRACKET_LEN)
        .extrude(params.CAM_BRACKET_W)
    )

    camera_body = (
        cq.Workplane("XY")
        .workplane(offset=z_cam_cz - 0.5 * params.CAM_BODY_H)
        .center(x_cam_cx, y_cam_cy)
        .rect(params.CAM_BODY_W, params.CAM_BODY_L)
        .extrude(params.CAM_BODY_H)
    )

    y_cam_front = y_cam_cy + 0.5 * params.CAM_BODY_L
    y_cam_rear = y_cam_cy - 0.5 * params.CAM_BODY_L

    # Fisheye lens barrel protruding +Y_tilt from camera front face
    xz_front = cq.Plane(
        origin=(x_cam_cx, y_cam_front, z_cam_cz),
        xDir=(1.0, 0.0, 0.0),
        normal=(0.0, 1.0, 0.0),
    )
    fisheye_lens = cq.Workplane(xz_front).circle(0.5 * params.FISHEYE_D).extrude(params.FISHEYE_L)

    # Telephoto zoom lens barrel + radial thumbscrew/finger clearance ring
    telephoto_lens = cq.Workplane(xz_front).circle(0.5 * params.TELEPHOTO_D).extrude(params.TELEPHOTO_L)
    telephoto_ring_clear = cq.Workplane(xz_front).circle(
        0.5 * params.TELEPHOTO_D + params.TELEPHOTO_THUMB_R
    ).extrude(params.TELEPHOTO_L)

    # 50 mm rear Micro-USB 3.0 plug clearance envelope directly behind the 29x29 mm camera rear face
    usb_clearance_box = (
        cq.Workplane("XY")
        .workplane(offset=z_cam_cz - 0.5 * (params.CAM_BODY_H - 1.0))
        .center(x_cam_cx, y_cam_rear - 0.5 * params.USB_REAR_CLEARANCE)
        .rect(params.CAM_BODY_W - 1.0, params.USB_REAR_CLEARANCE)
        .extrude(params.CAM_BODY_H - 1.0)
    )

    # 165-deg (85-deg half-angle) FOV cone originating at front center vertex of fisheye lens
    y_lens_vertex = y_cam_front + params.FISHEYE_L
    half_angle_rad = math.radians(params.FISHEYE_FOV_HALF_DEG)
    # Use axial distance L_axial along +Y_tilt so outer radius = L_axial * tan(85 deg) stays bounded & wide
    l_axial = 30.0
    r_cone = l_axial * math.tan(half_angle_rad)  # ~343 mm diameter wide-angle frustum!
    fov_profile = [
        (0.0, 0.0),
        (r_cone, l_axial),
        (0.0, l_axial),
    ]
    fov_cone_local = (
        cq.Workplane("XY")
        .polyline(fov_profile)
        .close()
        .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        .translate((x_cam_cx, y_lens_vertex, z_cam_cz))
    )

    return {
        "uneekor_bracket": _place_on_camera_head(bracket, slide_x, pan_deg, tilt_deg),
        "camera_body": _place_on_camera_head(camera_body, slide_x, pan_deg, tilt_deg),
        "fisheye_lens": _place_on_camera_head(fisheye_lens, slide_x, pan_deg, tilt_deg),
        "telephoto_lens": _place_on_camera_head(telephoto_lens, slide_x, pan_deg, tilt_deg),
        "telephoto_ring_clear": _place_on_camera_head(telephoto_ring_clear, slide_x, pan_deg, tilt_deg),
        "usb_clearance_box": _place_on_camera_head(usb_clearance_box, slide_x, pan_deg, tilt_deg),
        "fisheye_fov_cone": _place_on_camera_head(fov_cone_local, slide_x, pan_deg, tilt_deg),
    }


def get_table_reference_solids(
    slide_x: float = 0.0,
    pan_deg: float = 0.0,
    tilt_deg: float = 0.0,
    table_thickness: float = 2.0 * params.IN,
    rail_height: float = params.TABLE_RISER_DEFAULT_Z,
) -> dict[str, cq.Workplane]:
    """Return reference solids for the clamped tabletop slab + telephoto camera/USB envelope."""
    cam_refs = get_camera_reference_solids(slide_x=slide_x, pan_deg=pan_deg, tilt_deg=tilt_deg)
    rail_offset = (0.0, params.RISER_RAIL_BACK_Y, rail_height)
    shifted = {k: wp.translate(rail_offset) for k, wp in cam_refs.items()}
    tabletop = (
        cq.Workplane("XY")
        .workplane(offset=-table_thickness)
        .center(0.0, -140.0)
        .rect(320.0, 280.0)
        .extrude(table_thickness)
    )
    shifted["tabletop"] = tabletop
    return shifted


def make_wall_assembly(
    slide_x: float = 0.0,
    pan_deg: float = 0.0,
    tilt_deg: float = 0.0,
    locked: bool = True,
    include_camera_ghost: bool = True,
) -> cq.Assembly:
    """Build a color-coded CadQuery Assembly of the side wall-mounted camera slider."""
    assy = cq.Assembly(name="wall_slider_mount")

    colors = {
        "rail_wall": cq.Color(0.22, 0.25, 0.30, 1.0),
        "end_stop_left": cq.Color(0.85, 0.35, 0.15, 1.0),
        "end_stop_right": cq.Color(0.85, 0.35, 0.15, 1.0),
        "carriage": cq.Color(0.18, 0.48, 0.78, 1.0),
        "gib": cq.Color(0.90, 0.72, 0.15, 1.0),
        "pinion_knob": cq.Color(0.88, 0.38, 0.14, 1.0),
        "rack_lock": cq.Color(0.82, 0.20, 0.22, 1.0),
        "lock_thumb_cap": cq.Color(0.82, 0.20, 0.22, 1.0),
        "pan_tilt": cq.Color(0.25, 0.62, 0.45, 1.0),
        "camera_cradle": cq.Color(0.32, 0.72, 0.55, 1.0),
    }

    parts = get_wall_mounted_parts(
        slide_x=slide_x,
        pan_deg=pan_deg,
        tilt_deg=tilt_deg,
        locked=locked,
    )
    for name, wp in parts.items():
        assy.add(wp, name=name, color=colors[name])

    if include_camera_ghost:
        refs = get_camera_reference_solids(slide_x=slide_x, pan_deg=pan_deg, tilt_deg=tilt_deg)
        assy.add(refs["uneekor_bracket"], name="ref_uneekor_bracket", color=cq.Color(0.6, 0.6, 0.6, 0.75))
        assy.add(refs["camera_body"], name="ref_swing_optix_body", color=cq.Color(0.12, 0.12, 0.12, 0.75))
        assy.add(refs["fisheye_lens"], name="ref_fisheye_lens", color=cq.Color(0.15, 0.15, 0.18, 0.75))
        assy.add(refs["usb_clearance_box"], name="ref_usb_50mm_clearance", color=cq.Color(0.2, 0.8, 1.0, 0.20))

    return assy


def make_table_assembly(
    slide_x: float = 0.0,
    pan_deg: float = 0.0,
    tilt_deg: float = 0.0,
    table_thickness: float = 2.0 * params.IN,
    rail_height: float = params.TABLE_RISER_DEFAULT_Z,
    locked: bool = True,
    include_camera_ghost: bool = True,
) -> cq.Assembly:
    """Build a color-coded CadQuery Assembly of the rear (DTL) table-clamped slider."""
    assy = cq.Assembly(name="table_slider_mount")

    base_colors = {
        "rail_table": cq.Color(0.22, 0.25, 0.30, 1.0),
        "end_stop_left": cq.Color(0.85, 0.35, 0.15, 1.0),
        "end_stop_right": cq.Color(0.85, 0.35, 0.15, 1.0),
        "carriage": cq.Color(0.18, 0.48, 0.78, 1.0),
        "gib": cq.Color(0.90, 0.72, 0.15, 1.0),
        "pinion_knob": cq.Color(0.88, 0.38, 0.14, 1.0),
        "rack_lock": cq.Color(0.82, 0.20, 0.22, 1.0),
        "lock_thumb_cap": cq.Color(0.82, 0.20, 0.22, 1.0),
        "pan_tilt": cq.Color(0.25, 0.62, 0.45, 1.0),
        "camera_cradle": cq.Color(0.32, 0.72, 0.55, 1.0),
    }
    for side in ("left", "right"):
        base_colors[f"table_clamp_{side}"] = cq.Color(0.26, 0.30, 0.36, 1.0)
        base_colors[f"clamp_pad_{side}"] = cq.Color(0.15, 0.15, 0.18, 1.0)
        base_colors[f"clamp_swivel_{side}"] = cq.Color(0.45, 0.50, 0.55, 1.0)
        base_colors[f"clamp_knob_{side}"] = cq.Color(0.88, 0.38, 0.14, 1.0)
        base_colors[f"riser_{side}"] = cq.Color(0.20, 0.54, 0.68, 1.0)
        for idx in (0, 1):
            base_colors[f"riser_lock_cap_{side}_{idx}"] = cq.Color(0.82, 0.20, 0.22, 1.0)

    parts = get_table_mounted_parts(
        slide_x=slide_x,
        pan_deg=pan_deg,
        tilt_deg=tilt_deg,
        table_thickness=table_thickness,
        rail_height=rail_height,
        locked=locked,
    )
    for name, wp in parts.items():
        assy.add(wp, name=name, color=base_colors[name])

    if include_camera_ghost:
        refs = get_table_reference_solids(
            slide_x=slide_x,
            pan_deg=pan_deg,
            tilt_deg=tilt_deg,
            table_thickness=table_thickness,
            rail_height=rail_height,
        )
        assy.add(refs["tabletop"], name="ref_tabletop_2in", color=cq.Color(0.55, 0.42, 0.28, 0.35))
        assy.add(refs["uneekor_bracket"], name="ref_uneekor_bracket", color=cq.Color(0.6, 0.6, 0.6, 0.75))
        assy.add(refs["camera_body"], name="ref_swing_optix_body", color=cq.Color(0.12, 0.12, 0.12, 0.75))
        assy.add(refs["telephoto_lens"], name="ref_telephoto_lens", color=cq.Color(0.15, 0.15, 0.18, 0.75))
        assy.add(refs["usb_clearance_box"], name="ref_usb_50mm_clearance", color=cq.Color(0.2, 0.8, 1.0, 0.20))

    return assy


if __name__ == "__main__":
    import sys

    mode = sys.argv[1].lower() if len(sys.argv) > 1 else "both"
    if mode == "wall":
        target = make_wall_assembly()
    elif mode == "table":
        target = make_table_assembly()
    else:
        target = cq.Assembly(name="swing_optix_mounts")
        target.add(make_wall_assembly(), name="side_wall_mount")
        target.add(
            make_table_assembly(),
            name="rear_table_mount",
            loc=cq.Location((420.0, 0.0, 0.0)),
        )

    print(f"Built {target.name} assembly with {len(target.children)} components.")
    try:
        from ocp_vscode import show, Camera
        show(target, reset_camera=Camera.RESET)
    except Exception as exc:
        print(f"ocp_vscode preview skipped ({exc})")
