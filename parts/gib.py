"""Adjustable 45-degree tapered gib strip for zero-play dovetail preload.

Print orientation (sitting flat on XY plane, Z = 0):
- Flat bottom face (where the 3 x M3 preload screws bear) sits on Z = 0.
- X: longitudinal axis [-GIB_LEN/2, +GIB_LEN/2] (74.0 mm).
- Y: cross-section depth [-3.5, +3.5] (7.0 mm wide; maps to Y_wall in [4.5, 11.5]).
- Z: height from 3.6 mm on front edge (+Y) up at 45 deg to 10.6 mm on back edge (-Y).
"""

from __future__ import annotations

import cadquery as cq

import params


def make_gib(**overrides) -> cq.Workplane:
    """Build the 45-degree dovetail preload gib strip with 3 screw-indexing dimples."""
    cfg = {
        "length": params.GIB_LEN,
        "width": 7.0,
        "front_h": 3.6,
        "screw_count": params.GIB_SCREW_COUNT,
        "dimple_d": 3.8,
        "dimple_depth": 0.9,
    }
    cfg.update(overrides)

    length = cfg["length"]
    half_len = 0.5 * length
    width = cfg["width"]
    front_h = cfg["front_h"]
    back_h = front_h + width  # exact 45-degree top bearing slope

    hw = 0.5 * width
    profile_yz = [
        (-hw, 0.0),
        (hw, 0.0),
        (hw, front_h),
        (-hw, back_h),
    ]

    gib = (
        cq.Workplane("YZ")
        .workplane(offset=-half_len)
        .polyline(profile_yz)
        .close()
        .extrude(length)
    )

    n_screws = max(1, int(cfg["screw_count"]))
    if n_screws == 1 or length < 30.0:
        xs = [0.0]
    else:
        pitch_x = 24.0
        xs = [(-0.5 * (n_screws - 1) + i) * pitch_x for i in range(n_screws)]

    for x_pos in xs:
        dimple = (
            cq.Workplane("XY")
            .center(x_pos, 0.0)
            .circle(0.5 * cfg["dimple_d"])
            .extrude(cfg["dimple_depth"])
        )
        gib = gib.cut(dimple)

    return gib


if __name__ == "__main__":
    part = make_gib()
    bb = part.val().BoundingBox()
    print(f"gib valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
