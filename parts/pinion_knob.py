"""One-piece 18-tooth spur pinion + bearing journal + fluted hand knob.

Print orientation (sitting flat on XY plane, Z = 0):
- Gear back face sits flat on Z = 0 (Z_print increases along +Y_wall!).
- Z = 0.0 .. 9.0:   z = 18, m = 1.5 spur gear (30.0 mm tip dia, teeth in XY plane).
- Z = 9.0 .. 12.8:  45-deg cone from 23.0 mm (inside root circle) up to 30.6 mm journal.
- Z = 12.8 .. 16.5: 30.6 mm smooth cylindrical bearing journal (rides in 31.0 mm carriage bore).
- Z = 16.5 .. 18.7: 45-deg flare out to 35.0 mm retaining flange (outside carriage front face).
- Z = 18.7 .. 20.5: 35.0 mm vertical retaining rim (flat upward ledge at Z = 20.5 for M3 washer).
- Z = 20.5 .. 29.5: 28.0 mm fluted finger knob (0 overhangs anywhere, 0 supports).
"""

from __future__ import annotations

import math
import cadquery as cq

import params
from parts.gears import make_spur_gear_solid


def make_pinion_knob(**overrides) -> cq.Workplane:
    """Build the 1-piece drop-in pinion gear and fluted adjustment knob."""
    cfg = {
        "num_teeth": params.PINION_TEETH,
        "module": params.GEAR_MODULE,
        "pressure_angle_deg": params.PRESSURE_ANGLE_DEG,
        "gear_face_w": params.PINION_FACE_WIDTH,
        "journal_d": params.PINION_JOURNAL_D,
        "rim_d": params.PINION_KNOB_RIM_D,
        "rim_h": params.PINION_KNOB_RIM_H,
        "knob_d": params.PINION_KNOB_D,
        "knob_h": params.PINION_KNOB_H,
        "flute_count": 12,
        "flute_r": 2.2,
    }
    cfg.update(overrides)

    gear_h = cfg["gear_face_w"]                 # 9.0 mm (Y_wall = 6.5 .. 15.5)
    journal_r = 0.5 * cfg["journal_d"]          # 15.3 mm
    root_hub_r = 11.5                           # slightly inside 11.625 mm gear root radius
    cone1_h = journal_r - root_hub_r            # 3.8 mm exact 45-deg cone (Z = 9.0 .. 12.8)
    journal_top_z = params.CARRIAGE_FRONT_Y - params.PINION_GEAR_Y_MIN  # 23.0 - 6.5 = 16.5 mm
    journal_cyl_h = journal_top_z - (gear_h + cone1_h)                  # 3.7 mm

    rim_r = 0.5 * cfg["rim_d"]                  # 17.5 mm
    cone2_h = rim_r - journal_r                 # 2.2 mm exact 45-deg flare (Z = 16.5 .. 18.7)
    rim_h = cfg["rim_h"]                        # 1.8 mm (Z = 18.7 .. 20.5)
    rim_top_z = journal_top_z + cone2_h + rim_h # 20.5 mm (Y_wall = 27.0 mm)

    knob_r = 0.5 * cfg["knob_d"]                # 14.0 mm
    knob_h = cfg["knob_h"]                      # 9.0 mm (Z = 20.5 .. 29.5 -> Y_wall = 36.0 mm)
    total_h = rim_top_z + knob_h

    # 1. Involute spur gear at Z = 0 .. gear_h
    part = make_spur_gear_solid(
        num_teeth=cfg["num_teeth"],
        module=cfg["module"],
        pressure_angle_deg=cfg["pressure_angle_deg"],
        face_width=gear_h,
    )

    # 2. Revolved upper stack (Z = gear_h .. total_h) with <= 45-deg transitions
    revolve_pts = [
        (0.0, gear_h - 0.5),
        (root_hub_r, gear_h - 0.5),
        (root_hub_r, gear_h),
        (journal_r, gear_h + cone1_h),
        (journal_r, journal_top_z),
        (rim_r, journal_top_z + cone2_h),
        (rim_r, rim_top_z),
        (knob_r, rim_top_z),
        (knob_r, total_h),
        (0.0, total_h),
    ]
    upper_stack = cq.Workplane("XZ").polyline(revolve_pts).close().revolve(360.0, (0, 0, 0), (0, 1, 0))
    part = part.union(upper_stack)

    # 3. Cut finger flutes around the upper knob cylinder (Z = rim_top_z + 0.8 .. total_h)
    n_flutes = int(cfg["flute_count"])
    flute_r = cfg["flute_r"]
    flute_center_r = knob_r + 0.45 * flute_r
    flute_pts = [
        (
            flute_center_r * math.cos(2.0 * math.pi * i / n_flutes),
            flute_center_r * math.sin(2.0 * math.pi * i / n_flutes),
        )
        for i in range(n_flutes)
    ]
    flutes = (
        cq.Workplane("XY")
        .workplane(offset=rim_top_z + 1.0)
        .pushPoints(flute_pts)
        .circle(flute_r)
        .extrude(knob_h)
    )
    part = part.cut(flutes)

    # 4. Central weight-saving blind bore from top (keeps >= 4 mm solid floor)
    relief = (
        cq.Workplane("XY")
        .workplane(offset=6.0)
        .circle(5.0)
        .extrude(total_h)
    )
    part = part.cut(relief)

    return part


if __name__ == "__main__":
    part = make_pinion_knob()
    bb = part.val().BoundingBox()
    print(f"pinion_knob valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
