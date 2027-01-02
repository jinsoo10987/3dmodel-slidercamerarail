"""Build all printable parts for the Side Wall-Mounted Slider and export STEP / STL / 3MF."""

from __future__ import annotations

from pathlib import Path
from typing import Callable
import cadquery as cq

import params
from parts.rail import make_rail
from parts.gib import make_gib
from parts.end_stop import make_end_stop
from parts.carriage import make_carriage
from parts.pinion_knob import make_pinion_knob
from parts.rack_lock import make_lock_thumb_cap
from parts.pan_tilt import make_pan_tilt
from parts.camera_cradle import make_camera_cradle
from parts.test_fit_coupon import make_test_fit_coupon
from parts.table_clamp import (
    make_table_clamp,
    make_clamp_knob,
    make_clamp_swivel_pad,
    make_clamp_pad,
)
from parts.riser import make_riser

OUT_DIR = Path(__file__).resolve().parent / "out"
MESH_TOLERANCE = 0.01
MESH_ANGULAR_TOLERANCE = 0.1

PART_BUILDERS: dict[str, Callable[[], cq.Workplane]] = {
    "rail_wall": lambda: make_rail(num_teeth=params.WALL_RAIL_TEETH),
    "rail_table": lambda: make_rail(num_teeth=params.TABLE_RAIL_TEETH, dual_bolt_ends=True),
    "gib": make_gib,
    "end_stop": make_end_stop,
    "carriage": make_carriage,
    "pinion_knob": make_pinion_knob,
    "lock_thumb_cap": make_lock_thumb_cap,
    "pan_tilt": make_pan_tilt,
    "camera_cradle": make_camera_cradle,
    "test_fit_coupon": make_test_fit_coupon,
    "table_clamp": make_table_clamp,
    "clamp_knob": make_clamp_knob,
    "clamp_swivel_pad": make_clamp_swivel_pad,
    "clamp_pad": make_clamp_pad,
    "riser": make_riser,
}


def export_all(
    out_dir: Path = OUT_DIR,
    include_plates: bool = True,
) -> dict[str, tuple[float, float, float]]:
    """Build, validate, and export STEP, STL, and 3MF files for all parts and H2D plates."""
    step_dir = out_dir / "step"
    stl_dir = out_dir / "stl"
    threemf_dir = out_dir / "3mf"
    for d, ext in ((step_dir, "*.step"), (stl_dir, "*.stl"), (threemf_dir, "*.3mf")):
        d.mkdir(parents=True, exist_ok=True)
        for stale in d.glob(ext):
            if stale.stem not in PART_BUILDERS:
                stale.unlink()

    bboxes: dict[str, tuple[float, float, float]] = {}

    print(f"{'Part':<18} | {'Valid':<5} | {'X (mm)':>8} | {'Y (mm)':>8} | {'Z (mm)':>8} | {'Zmin':>6}")
    print("-" * 68)

    for name, builder in PART_BUILDERS.items():
        wp = builder()
        solid = wp.val()
        solids = wp.solids().vals()
        valid = solid.isValid() and len(solids) == 1
        bb = solid.BoundingBox()

        print(
            f"{name:<18} | {str(valid):<5} | {bb.xlen:8.2f} | {bb.ylen:8.2f} | {bb.zlen:8.2f} | {bb.zmin:6.2f}"
        )

        if not valid:
            raise RuntimeError(f"Part '{name}' failed B-rep validity check (solids={len(solids)})")
        if abs(bb.zmin) > 1e-3:
            raise RuntimeError(f"Part '{name}' does not sit on Z=0 bed plane (zmin={bb.zmin:.4f})")

        xy_sorted = sorted((bb.xlen, bb.ylen))
        bed_sorted = sorted((params.BED_SINGLE_X, params.BED_SINGLE_Y))
        if xy_sorted[0] > bed_sorted[0] or xy_sorted[1] > bed_sorted[1] or bb.zlen > params.BED_SINGLE_Z:
            raise RuntimeError(f"Part '{name}' exceeds Bambu Lab H2D build volume: {bb.xlen}x{bb.ylen}x{bb.zlen}")

        cq.exporters.export(wp, str(step_dir / f"{name}.step"))
        cq.exporters.export(
            wp,
            str(stl_dir / f"{name}.stl"),
            tolerance=MESH_TOLERANCE,
            angularTolerance=MESH_ANGULAR_TOLERANCE,
        )
        cq.exporters.export(
            wp,
            str(threemf_dir / f"{name}.3mf"),
            tolerance=MESH_TOLERANCE,
            angularTolerance=MESH_ANGULAR_TOLERANCE,
        )
        bboxes[name] = (bb.xlen, bb.ylen, bb.zlen)

    if include_plates:
        from pack_plates import pack_all_plates

        pack_all_plates(
            builders=PART_BUILDERS,
            plates_dir=out_dir / "plates",
            color_plates_dir=out_dir / "plates_by_color",
        )

    return bboxes


if __name__ == "__main__":
    import sys

    export_all(include_plates="--no-plates" not in sys.argv[1:])
