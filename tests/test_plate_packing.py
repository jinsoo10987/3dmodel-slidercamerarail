"""Automated XML, bounding-box, Z=0, bed-fit, and non-overlap tests for H2D packed .3mf plates."""

from __future__ import annotations

from collections import Counter
import itertools
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import params
from export import PART_BUILDERS
from pack_plates import (
    ALL_RIGID_QUANTITIES,
    REAR_MOUNT_QUANTITIES,
    SIDE_MOUNT_QUANTITIES,
    TEST_COUPON_QUANTITIES,
    TPU_PAD_QUANTITIES,
    pack_all_plates,
)

NS_3MF = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}


def _parse_plate_bboxes(
    path_3mf: Path,
) -> list[tuple[str, float, float, float, float, float, float]]:
    """Parse a 3MF plate and return transformed (name, xmin, xmax, ymin, ymax, zmin, zmax) per item."""
    with ZipFile(path_3mf) as zf:
        root = ET.fromstring(zf.read("3D/3dmodel.model"))

    objects: dict[str, tuple[str, list[tuple[float, float, float]]]] = {}
    for obj in root.findall("./m:resources/m:object", NS_3MF):
        oid = obj.attrib["id"]
        name = obj.attrib["name"]
        verts = [
            (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
            for v in obj.findall("./m:mesh/m:vertices/m:vertex", NS_3MF)
        ]
        objects[oid] = (name, verts)

    placed_boxes: list[tuple[str, float, float, float, float, float, float]] = []
    for item in root.findall("./m:build/m:item", NS_3MF):
        oid = item.attrib["objectid"]
        name, verts = objects[oid]
        m = [float(x) for x in item.attrib["transform"].split()]
        assert len(m) == 12
        m00, m01, m02, m10, m11, m12, m20, m21, m22, tx, ty, tz = m

        xs, ys, zs = [], [], []
        for vx, vy, vz in verts:
            xs.append(m00 * vx + m10 * vy + m20 * vz + tx)
            ys.append(m01 * vx + m11 * vy + m21 * vz + ty)
            zs.append(m02 * vx + m12 * vy + m22 * vz + tz)
        placed_boxes.append((name, min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))

    return placed_boxes


class TestPlatePacking(unittest.TestCase):
    def test_packed_h2d_plates_valid_non_overlapping_and_complete(self) -> None:
        """All packed .3mf plates must contain exact object counts, sit on Z=0, fit 300x320, and never overlap."""
        with tempfile.TemporaryDirectory() as tmpdir:
            plates_dir = Path(tmpdir)
            exported = pack_all_plates(builders=PART_BUILDERS, plates_dir=plates_dir)

            # Check single-job side, rear, coupon, and TPU plates
            expected_single = {
                "h2d_side_mount_plate.3mf": SIDE_MOUNT_QUANTITIES,
                "h2d_rear_mount_plate.3mf": REAR_MOUNT_QUANTITIES,
                "h2d_test_coupon_plate.3mf": TEST_COUPON_QUANTITIES,
                "h2d_tpu_pads_plate.3mf": TPU_PAD_QUANTITIES,
            }
            for fname, expected_qty in expected_single.items():
                self.assertIn(fname, exported)
                boxes = _parse_plate_bboxes(plates_dir / fname)
                actual_qty = Counter(b[0] for b in boxes)
                self.assertEqual(dict(actual_qty), expected_qty)

            # Check max-pack plates sum cleanly to ALL_RIGID_QUANTITIES across <= 2 plates
            max_files = sorted(p for p in exported if p.startswith("h2d_max_pack_plate"))
            self.assertGreaterEqual(len(max_files), 1)
            self.assertLessEqual(len(max_files), 2)
            combined_qty: Counter[str] = Counter()
            for fname in max_files:
                boxes = _parse_plate_bboxes(plates_dir / fname)
                combined_qty.update(b[0] for b in boxes)
            self.assertEqual(dict(combined_qty), ALL_RIGID_QUANTITIES)

            # Validate bed limits, Z=0 seating, and >= 3.8 mm spacing on every generated plate
            for fname in exported:
                with self.subTest(plate=fname):
                    boxes = _parse_plate_bboxes(plates_dir / fname)
                    for name, x0, x1, y0, y1, z0, z1 in boxes:
                        self.assertGreaterEqual(x0, 0.0, f"{fname}:{name} xmin={x0:.2f} < 0")
                        self.assertLessEqual(x1, params.BED_DUAL_X, f"{fname}:{name} xmax={x1:.2f} > 300")
                        self.assertGreaterEqual(y0, 0.0, f"{fname}:{name} ymin={y0:.2f} < 0")
                        self.assertLessEqual(y1, params.BED_DUAL_Y, f"{fname}:{name} ymax={y1:.2f} > 320")
                        self.assertAlmostEqual(z0, 0.0, delta=1e-2, msg=f"{fname}:{name} zmin={z0:.3f}")
                        self.assertLessEqual(z1, params.BED_DUAL_Z)

                    for (n1, ax0, ax1, ay0, ay1, _, _), (n2, bx0, bx1, by0, by1, _, _) in itertools.combinations(boxes, 2):
                        gap_x = max(ax0 - bx1, bx0 - ax1)
                        gap_y = max(ay0 - by1, by0 - ay1)
                        sep = max(gap_x, gap_y)
                        self.assertGreaterEqual(
                            sep,
                            params.PLATE_PART_GAP - 0.25,
                            f"{fname}: '{n1}' and '{n2}' too close/overlapping (gap={sep:.2f} mm)",
                        )


if __name__ == "__main__":
    unittest.main()
