"""Analytical 20-degree involute gear rack and spur gear builders in pure CadQuery.

All profiles follow standard ISO 53 involute tooth geometry so the rail rack,
18-tooth spur pinion, and 3-tooth locking pawl share exact pitch and pressure-angle
math without requiring external git dependencies.
"""

from __future__ import annotations

import math
import cadquery as cq

import params


def make_rack_solid(
    num_teeth: int,
    module: float = params.GEAR_MODULE,
    pressure_angle_deg: float = params.PRESSURE_ANGLE_DEG,
    face_width: float = params.RACK_FACE_WIDTH,
    base_height: float = 1.5,
    backlash: float = 0.5 * params.GEAR_BACKLASH,
    addendum_scale: float = 1.0,
    dedendum_scale: float = 1.25,
) -> cq.Workplane:
    """Build a straight-sided involute gear rack in the XY plane extruded along +Z.

    Coordinate frame of returned solid:
    - X: centered in [-L/2, +L/2], where L = num_teeth * pi * module.
      Tooth i (0..num_teeth-1) is centered at -L/2 + (i + 0.5) * pitch.
    - Y: pitch line at Y = 0; root line at Y = -dedendum; tooth tips at Y = +addendum;
      solid backing extends down to Y = -dedendum - base_height.
    - Z: [0, face_width].
    """
    pitch = math.pi * module
    alpha = math.radians(pressure_angle_deg)
    tan_a = math.tan(alpha)

    h_a = addendum_scale * module
    h_f = dedendum_scale * module
    total_len = num_teeth * pitch
    half_len = 0.5 * total_len

    # Half tooth thickness at pitch line (Y = 0)
    w_pitch = 0.25 * pitch - 0.5 * backlash
    w_tip = w_pitch - h_a * tan_a
    w_root = w_pitch + h_f * tan_a

    if w_tip <= 0.05:
        raise ValueError(f"Rack tooth tip too thin ({w_tip:.3f} mm)")
    if w_root >= 0.5 * pitch - 0.02:
        raise ValueError(f"Rack tooth roots overlap ({w_root:.3f} mm vs {0.5 * pitch:.3f} mm)")

    y_root = -h_f
    y_tip = h_a
    y_base = y_root - base_height

    pts: list[tuple[float, float]] = [(-half_len, y_base), (-half_len, y_root)]
    for i in range(num_teeth):
        xc = -half_len + (i + 0.5) * pitch
        pts.append((xc - w_root, y_root))
        pts.append((xc - w_tip, y_tip))
        pts.append((xc + w_tip, y_tip))
        pts.append((xc + w_root, y_root))

    pts.append((half_len, y_root))
    pts.append((half_len, y_base))

    return cq.Workplane("XY").polyline(pts).close().extrude(face_width)


def make_spur_gear_solid(
    num_teeth: int = params.PINION_TEETH,
    module: float = params.GEAR_MODULE,
    pressure_angle_deg: float = params.PRESSURE_ANGLE_DEG,
    face_width: float = params.PINION_FACE_WIDTH,
    backlash: float = 0.5 * params.GEAR_BACKLASH,
    involute_steps: int = 10,
    root_arc_steps: int = 4,
) -> cq.Workplane:
    """Build a true involute spur gear centered at (0, 0) in XY, extruded along +Z.

    Tooth 0 is centered along the +X axis (angle = 0).
    """
    alpha = math.radians(pressure_angle_deg)
    r_p = 0.5 * module * num_teeth
    r_b = r_p * math.cos(alpha)
    r_a = r_p + 1.0 * module
    r_f = r_p - 1.25 * module

    inv_alpha = math.tan(alpha) - alpha
    half_tooth_angle_pitch = (math.pi / (2.0 * num_teeth)) - (backlash / (2.0 * r_p))
    theta_base = half_tooth_angle_pitch + inv_alpha

    t_min = 0.0 if r_f <= r_b else math.sqrt((r_f / r_b) ** 2 - 1.0)
    t_max = math.sqrt((r_a / r_b) ** 2 - 1.0)

    # Sample one tooth's lower (-theta) and upper (+theta) involute flanks
    lower_flank: list[tuple[float, float]] = []
    upper_flank: list[tuple[float, float]] = []

    if r_f < r_b:
        lower_flank.append((r_f, -theta_base))

    for step in range(involute_steps + 1):
        t = t_min + (t_max - t_min) * (step / involute_steps)
        r = r_b * math.sqrt(1.0 + t * t)
        roll_offset = t - math.atan(t)
        theta = theta_base - roll_offset
        lower_flank.append((r, -theta))
        upper_flank.append((r, theta))

    upper_flank.reverse()
    if r_f < r_b:
        upper_flank.append((r_f, theta_base))

    tooth_pitch_angle = 2.0 * math.pi / num_teeth
    pts: list[tuple[float, float]] = []

    for i in range(num_teeth):
        rot = i * tooth_pitch_angle
        # Lower flank (root -> tip)
        for r, th in lower_flank:
            ang = rot + th
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        # Short outer tip arc midpoint
        th_tip = upper_flank[0][1]
        pts.append((r_a * math.cos(rot), r_a * math.sin(rot)))
        # Upper flank (tip -> root)
        for r, th in upper_flank:
            ang = rot + th
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        # Root arc to next tooth's lower root point
        next_rot = (i + 1) * tooth_pitch_angle
        th_end = rot + theta_base
        th_next = next_rot - theta_base
        for s in range(1, root_arc_steps):
            ang = th_end + (th_next - th_end) * (s / root_arc_steps)
            pts.append((r_f * math.cos(ang), r_f * math.sin(ang)))

    return cq.Workplane("XY").polyline(pts).close().extrude(face_width)
