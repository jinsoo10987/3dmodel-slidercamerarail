"""Automated geometric, bed-fit, interference, USB/telephoto-ring, and tabletop tests for Phase 2."""

from __future__ import annotations

import itertools
import math
import unittest
import cadquery as cq

import params
from export import PART_BUILDERS
from assembly import get_table_mounted_parts, get_table_reference_solids


def _intersection_volume(a: cq.Workplane, b: cq.Workplane) -> float:
    """Compute exact 3D boolean intersection volume (mm^3) between two solids."""
    bba = a.val().BoundingBox()
    bbb = b.val().BoundingBox()
    if (
        bba.xmax <= bbb.xmin + 1e-4
        or bbb.xmax <= bba.xmin + 1e-4
        or bba.ymax <= bbb.ymin + 1e-4
        or bbb.ymax <= bba.ymin + 1e-4
        or bba.zmax <= bbb.zmin + 1e-4
        or bbb.zmax <= bba.zmin + 1e-4
    ):
        return 0.0

    inter = a.intersect(b)
    solids = inter.solids().vals()
    return sum(s.Volume() for s in solids)


class TestTableSliderMount(unittest.TestCase):
    def test_phase2_parts_valid_on_bed_and_fit_h2d(self) -> None:
        """All Phase 2 parts (including 63T rail_table) must be single valid solids on Z=0 fitting H2D."""
        dual_xy = sorted((params.BED_DUAL_X, params.BED_DUAL_Y))
        phase2_names = (
            "rail_table",
            "table_clamp",
            "clamp_knob",
            "clamp_swivel_pad",
            "clamp_pad",
            "riser",
        )
        for name in phase2_names:
            with self.subTest(part=name):
                wp = PART_BUILDERS[name]()
                solids = wp.solids().vals()
                self.assertEqual(len(solids), 1, f"{name} produced {len(solids)} disconnected solids")
                self.assertTrue(wp.val().isValid(), f"{name} is not a valid B-rep solid")
                self.assertGreater(wp.val().Volume(), 10.0)

                bb = wp.val().BoundingBox()
                self.assertAlmostEqual(bb.zmin, 0.0, places=3, msg=f"{name} does not sit on Z=0")
                part_xy = sorted((bb.xlen, bb.ylen))
                self.assertLessEqual(part_xy[0], dual_xy[0], f"{name} exceeds H2D dual-nozzle X/Y")
                self.assertLessEqual(part_xy[1], dual_xy[1], f"{name} exceeds H2D dual-nozzle X/Y")
                self.assertLessEqual(bb.zlen, params.BED_DUAL_Z, f"{name} exceeds H2D dual-nozzle Z")

                if name == "rail_table":
                    expected_len = params.TABLE_RAIL_TEETH * math.pi * params.GEAR_MODULE
                    self.assertAlmostEqual(bb.xlen, expected_len, delta=0.05)

    def test_no_part_collisions_across_adjustable_heights_and_tabletops(self) -> None:
        """Rear assembly must have zero interference across drop-down/flip-up heights, travel, aim, and tabletops."""
        pitch = params.RACK_PITCH
        test_poses = [
            (0.0, 0.0, 0.0, 2.0 * params.IN, -140.0, True),    # default drop-down (>3.6 ft table)
            (-22.0 * pitch, 15.0, 15.0, 2.0 * params.IN, -220.0, True),  # deep drop-down limit
            (22.0 * pitch, -15.0, -15.0, 2.0 * params.IN, -72.0, True),  # upper drop-down limit
            (11.5 * pitch, 15.0, -15.0, 0.5 * params.IN, -4.0, False),   # lower flip-up limit
            (-11.5 * pitch, -15.0, 15.0, 0.5 * params.IN, 170.0, False), # flip-up high (short table)
        ]
        for slide_x, pan_deg, tilt_deg, t_thick, rail_h, locked in test_poses:
            with self.subTest(
                slide_x=round(slide_x, 1),
                pan=pan_deg,
                tilt=tilt_deg,
                thick=round(t_thick, 1),
                rail_h=rail_h,
                locked=locked,
            ):
                parts = get_table_mounted_parts(
                    slide_x=slide_x,
                    pan_deg=pan_deg,
                    tilt_deg=tilt_deg,
                    table_thickness=t_thick,
                    rail_height=rail_h,
                    locked=locked,
                )
                for (n1, p1), (n2, p2) in itertools.combinations(parts.items(), 2):
                    vol = _intersection_volume(p1, p2)
                    self.assertLess(
                        vol,
                        1e-2,
                        f"Collision ({vol:.4f} mm^3) between '{n1}' and '{n2}' at "
                        f"slide_x={slide_x:.1f}, pan={pan_deg}, tilt={tilt_deg}, t={t_thick:.1f}, h={rail_h}",
                    )

    def test_telephoto_lens_ring_usb_and_tabletop_clearances(self) -> None:
        """Zero interference with telephoto zoom rings, >=50 mm USB clearance, and the clamped tabletop."""
        test_poses = [
            (0.0, 0.0, 0.0, 2.0 * params.IN, -140.0),
            (0.0, 15.0, 15.0, 2.0 * params.IN, -220.0),
            (0.0, -15.0, -15.0, 2.0 * params.IN, -72.0),
            (-22.0 * params.RACK_PITCH, -15.0, 0.0, 0.5 * params.IN, -4.0),
            (22.0 * params.RACK_PITCH, 15.0, 0.0, 0.5 * params.IN, 170.0),
        ]
        for slide_x, pan_deg, tilt_deg, t_thick, rail_h in test_poses:
            with self.subTest(slide_x=round(slide_x, 1), pan=pan_deg, tilt=tilt_deg, thick=round(t_thick, 1), rail_h=rail_h):
                parts = get_table_mounted_parts(
                    slide_x=slide_x,
                    pan_deg=pan_deg,
                    tilt_deg=tilt_deg,
                    table_thickness=t_thick,
                    rail_height=rail_h,
                    locked=True,
                )
                refs = get_table_reference_solids(
                    slide_x=slide_x,
                    pan_deg=pan_deg,
                    tilt_deg=tilt_deg,
                    table_thickness=t_thick,
                    rail_height=rail_h,
                )
                for part_name, part_wp in parts.items():
                    for ref_key in (
                        "uneekor_bracket",
                        "camera_body",
                        "telephoto_lens",
                        "telephoto_ring_clear",
                        "usb_clearance_box",
                        "tabletop",
                    ):
                        vol = _intersection_volume(part_wp, refs[ref_key])
                        self.assertLess(
                            vol,
                            1e-2,
                            f"Part '{part_name}' encroaches ({vol:.4f} mm^3) into '{ref_key}' at "
                            f"slide_x={slide_x:.1f}, pan={pan_deg}, tilt={tilt_deg}, t={t_thick:.1f}, h={rail_h}",
                        )


if __name__ == "__main__":
    unittest.main()
