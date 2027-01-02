"""Automated XML, bounding-box, Z=0, bed-fit, and non-overlap tests for H2D packed .3mf plates."""

from __future__ import annotations

from collections import Counter
import itertools
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import params
from export import PART_BUILDERS
from pack_plates import (
    ALL_RIGID_QUANTITIES,
    COLOR_PLATE_SPECS,
    H2D_BED_CENTER_X,
    KADRICK_REPRINT_QUANTITIES,
    MULTIPLATE_GRID_COLS,
    MULTIPLATE_PITCH_X,
    MULTIPLATE_PITCH_Y,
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
            exported = pack_all_plates(
                builders=PART_BUILDERS,
                plates_dir=plates_dir,
                color_plates_dir=None,
            )

            # Check single-job side, rear, coupon, and TPU plates
            self.assertNotIn("rack_lock", PART_BUILDERS)
            self.assertEqual(SIDE_MOUNT_QUANTITIES["lock_thumb_cap"], 1)
            self.assertEqual(REAR_MOUNT_QUANTITIES["lock_thumb_cap"], 1)
            self.assertEqual(ALL_RIGID_QUANTITIES["lock_thumb_cap"], 2)
            self.assertNotIn("rack_lock", ALL_RIGID_QUANTITIES)

            expected_single = {
                "h2d_side_mount_plate.3mf": SIDE_MOUNT_QUANTITIES,
                "h2d_rear_mount_plate.3mf": REAR_MOUNT_QUANTITIES,
                "h2d_test_coupon_plate.3mf": TEST_COUPON_QUANTITIES,
                "h2d_tpu_pads_plate.3mf": TPU_PAD_QUANTITIES,
                "h2d_kadrick_reprint_plate.3mf": KADRICK_REPRINT_QUANTITIES,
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

    def test_color_grouped_h2d_plates_valid_complete_and_non_overlapping(self) -> None:
        """Color-grouped H2D plates and combined 7-plate .3mf project must be valid, complete, and collision-free."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            plates_dir = tmp / "plates"
            color_dir = tmp / "plates_by_color"
            exported = pack_all_plates(
                builders=PART_BUILDERS,
                plates_dir=plates_dir,
                color_plates_dir=color_dir,
            )

            rigid_total: Counter[str] = Counter()
            tpu_total: Counter[str] = Counter()

            for spec in COLOR_PLATE_SPECS:
                fname = f"h2d_color_{spec.key}.3mf"
                self.assertIn(f"by_color/{fname}", exported)
                fpath = color_dir / fname
                self.assertTrue(fpath.is_file())

                with ZipFile(fpath) as zf:
                    root = ET.fromstring(zf.read("3D/3dmodel.model"))
                base_mat = root.find("./m:resources/m:basematerials/m:base", NS_3MF)
                self.assertIsNotNone(base_mat, f"{fname} missing <basematerials>")
                self.assertEqual(base_mat.attrib["displaycolor"].upper(), f"{spec.color_hex.upper()}FF")

                boxes = _parse_plate_bboxes(fpath)
                actual_qty = Counter(b[0] for b in boxes)
                self.assertEqual(dict(actual_qty), spec.quantities)
                if spec.filament_type == "TPU":
                    tpu_total.update(actual_qty)
                else:
                    rigid_total.update(actual_qty)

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
                    self.assertGreaterEqual(
                        max(gap_x, gap_y),
                        params.PLATE_PART_GAP - 0.25,
                        f"{fname}: '{n1}' and '{n2}' too close/overlapping",
                    )

            self.assertEqual(dict(rigid_total), ALL_RIGID_QUANTITIES)
            self.assertEqual(dict(tpu_total), TPU_PAD_QUANTITIES)

            # Validate the combined Bambu Studio 7-plate project .3mf
            multi_path = color_dir / "h2d_all_colors_multiplate.3mf"
            self.assertIn("by_color/h2d_all_colors_multiplate.3mf", exported)
            self.assertTrue(multi_path.is_file())

            with ZipFile(multi_path) as zf:
                names = set(zf.namelist())
                for req in (
                    "3D/3dmodel.model",
                    "3D/_rels/3dmodel.model.rels",
                    "Metadata/model_settings.config",
                    "Metadata/project_settings.config",
                    "Metadata/slice_info.config",
                ):
                    self.assertIn(req, names)

                model_root = ET.fromstring(zf.read("3D/3dmodel.model"))
                settings_root = ET.fromstring(zf.read("Metadata/model_settings.config"))
                project_cfg = json.loads(zf.read("Metadata/project_settings.config"))

                # Verify every sub-object mesh is watertight (welded vertices, 0 open boundary edges)
                for obj_path in sorted(n for n in names if n.startswith("3D/Objects/")):
                    obj_root = ET.fromstring(zf.read(obj_path))
                    dir_edges: Counter[tuple[int, int]] = Counter()
                    for tri in obj_root.findall(".//m:triangle", NS_3MF):
                        v1, v2, v3 = int(tri.attrib["v1"]), int(tri.attrib["v2"]), int(tri.attrib["v3"])
                        dir_edges[(v1, v2)] += 1
                        dir_edges[(v2, v3)] += 1
                        dir_edges[(v3, v1)] += 1
                    open_edges = sum(
                        abs(cnt - dir_edges[(b, a)]) for (a, b), cnt in dir_edges.items() if cnt > dir_edges[(b, a)]
                    )
                    self.assertEqual(open_edges, 0, f"{obj_path} has {open_edges} open boundary edges")

            self.assertEqual(project_cfg.get("printer_model"), "Bambu Lab H2D")
            self.assertEqual(len(project_cfg.get("extruder_type", [])), len(project_cfg.get("nozzle_diameter", [])))
            self.assertEqual(len(project_cfg.get("filament_colour", [])), len(COLOR_PLATE_SPECS))
            self.assertEqual(len(project_cfg.get("filament_type", [])), len(COLOR_PLATE_SPECS))
            self.assertEqual(len(project_cfg.get("filament_diameter_map", [])), len(COLOR_PLATE_SPECS))
            self.assertEqual(len(project_cfg.get("filament_extruder_variant", [])), len(COLOR_PLATE_SPECS))
            self.assertEqual(len(project_cfg.get("filament_self_index", [])), len(COLOR_PLATE_SPECS))
            self.assertEqual(len(project_cfg.get("filament_retraction_length", [])), len(COLOR_PLATE_SPECS))
            self.assertEqual(len(project_cfg.get("different_settings_to_system", [])), 2 + len(COLOR_PLATE_SPECS))
            self.assertNotIn("Bambu TPU 95A HF @BBL H2D", project_cfg.get("filament_settings_id", []))

            plates = settings_root.findall("./plate")
            self.assertEqual(len(plates), len(COLOR_PLATE_SPECS))

            total_instances = 0
            for idx, (plate_el, spec) in enumerate(zip(plates, COLOR_PLATE_SPECS), start=1):
                meta = {m.attrib["key"]: m.attrib["value"] for m in plate_el.findall("./metadata")}
                self.assertEqual(meta["plater_id"], str(idx))
                self.assertEqual(meta["plater_name"], spec.title)
                instances = plate_el.findall("./model_instance")
                self.assertEqual(len(instances), sum(spec.quantities.values()))
                total_instances += len(instances)

            self.assertEqual(total_instances, sum(ALL_RIGID_QUANTITIES.values()) + sum(TPU_PAD_QUANTITIES.values()))

            # Check build items in 3D/3dmodel.model sit inside their expected 3-column H2D plate grid slots
            build_items = model_root.findall("./m:build/m:item", NS_3MF)
            self.assertEqual(len(build_items), total_instances)
            cursor = 0
            for p_idx, spec in enumerate(COLOR_PLATE_SPECS):
                count = sum(spec.quantities.values())
                col = p_idx % MULTIPLATE_GRID_COLS
                row = p_idx // MULTIPLATE_GRID_COLS
                bed_center_x = H2D_BED_CENTER_X + col * MULTIPLATE_PITCH_X
                bed_origin_y = row * MULTIPLATE_PITCH_Y
                for item in build_items[cursor : cursor + count]:
                    parts = item.attrib["transform"].split()
                    tx, ty = float(parts[9]), float(parts[10])
                    self.assertGreater(tx, bed_center_x - 0.5 * params.BED_DUAL_X)
                    self.assertLess(tx, bed_center_x + 0.5 * params.BED_DUAL_X)
                    self.assertGreater(ty, bed_origin_y)
                    self.assertLess(ty, bed_origin_y + params.BED_DUAL_Y)
                cursor += count


if __name__ == "__main__":
    unittest.main()
