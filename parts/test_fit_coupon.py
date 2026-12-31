"""Short 8-tooth rail calibration coupon for verifying fits before full print.

Print this (~20 min) along with `gib.py` and `rack_lock.py` to test:
1. Dovetail + gib sliding clearance (`params.CLEAR_SLIDE`).
2. 3-tooth pawl engagement with the module-1.5 rack teeth.
3. M3 (Ø 4.0 x 5.5 mm for Kadrick M3x5) and M4 (Ø 5.1 x 8.5 mm for Kadrick M4x8) heat-set insert test holes.
"""

from __future__ import annotations

import cadquery as cq

import params
from parts.rail import make_rail


def make_test_fit_coupon(**overrides) -> cq.Workplane:
    """Build an 8-tooth (37.7 mm) mini rail slice with M3 & M4 insert test holes."""
    num_teeth = overrides.pop("num_teeth", params.COUPON_RAIL_TEETH)
    coupon = make_rail(num_teeth=num_teeth, add_scale_marks=False, **overrides)

    # Add one vertical M3 insert pocket and one M4 insert pocket on the upper front land
    # so both heat-set insert sizes can be checked on the same quick test print.
    upper_land_y = 0.5 * (params.RAIL_POCKET_HALF_H + 0.5 * params.RAIL_HEIGHT)  # 25.5 mm
    m3_test = (
        cq.Workplane("XY")
        .workplane(offset=params.RAIL_DEPTH - params.M3_INSERT_DEPTH)
        .center(-9.0, upper_land_y)
        .circle(0.5 * params.M3_INSERT_D)
        .extrude(params.M3_INSERT_DEPTH + 0.5)
    )
    m4_test = (
        cq.Workplane("XY")
        .workplane(offset=params.RAIL_DEPTH - params.M4_INSERT_DEPTH)
        .center(9.0, upper_land_y)
        .circle(0.5 * params.M4_INSERT_D)
        .extrude(params.M4_INSERT_DEPTH + 0.5)
    )
    return coupon.cut(m3_test).cut(m4_test)


if __name__ == "__main__":
    part = make_test_fit_coupon()
    bb = part.val().BoundingBox()
    print(f"test_fit_coupon valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
