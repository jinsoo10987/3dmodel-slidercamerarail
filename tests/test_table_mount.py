"""Automated geometric, bed-fit, interference, USB/telephoto-ring, and tabletop tests for Phase 2."""

from __future__ import annotations

import itertools
import math
import unittest
import cadquery as cq

import params
from export import PART_BUILDERS
from assembly import (
    get_table_mounted_parts,
    get_table_reference_solids,
    get_table_fastener_solids,
)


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
        """All Phase 2 parts (including 62T rail_table) must be single valid solids on Z=0 fitting H2D."""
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

    def test_riser_m4x25_teks_washer_and_table_fasteners(self) -> None:
        """Verify 4x M4x25 SHCS + Teks 5/8\" bonded washers clamp risers cleanly and clear rail_table."""
        # Teks 5/8" (15.875 mm OD) bridges across 9.8 mm riser recess onto the 28 mm flat bar face (+36.5 mm)
        bearing_per_side = 0.5 * (params.TEKS_WASHER_OD - params.RISER_SLOT_CBORE_D)
        self.assertGreaterEqual(bearing_per_side, 3.0, "Teks washer does not bridge riser recess cleanly")
        self.assertLess(params.TEKS_WASHER_OD, params.RISER_WIDTH)

        # Riser outer face (+36.5 mm) to clamp spine keyway floor / insert face (+20.5 mm) = 16.0 mm
        riser_to_insert_face = params.RISER_BAR_T + params.CLAMP_KEY_DEPTH  # 16.0 mm
        for screw_len in (params.RISER_LOCK_SCREW_LEN, 26.0):
            for washer_t in (params.TEKS_WASHER_T_MIN, params.TEKS_WASHER_T, params.TEKS_WASHER_T_MAX):
                engage = screw_len - washer_t - riser_to_insert_face
                self.assertGreaterEqual(
                    engage,
                    5.5,
                    f"Insufficient M4 insert engagement for M4x{screw_len:.0f} ({engage:.2f} mm)",
                )
                self.assertLessEqual(
                    engage,
                    params.M4_INSERT_DEPTH - 0.7 + 1e-6,
                    f"M4x{screw_len:.0f} bottoms out in {params.M4_INSERT_DEPTH} mm clamp pocket ({engage:.2f} mm)",
                )
                head_front_y = params.CLAMP_SPINE_OUT_Y + params.RISER_BAR_T + washer_t + 4.0
                self.assertLessEqual(
                    head_front_y,
                    params.RISER_RAIL_BACK_Y - 7.5,
                    f"M4x{screw_len:.0f} head too close behind rail_table ({params.RISER_RAIL_BACK_Y - head_front_y:.2f} mm)",
                )

        # rail_table to riser stepped head: 4x M4 x 10 mm low-head SHCS (6.0 - 3.2 = 2.8 mm web -> 7.2 mm engage)
        rail_web = params.RAIL_BACK_T - params.WALL_SCREW_CBORE_DEPTH
        rail_bolt_engage = 10.0 - rail_web
        self.assertGreaterEqual(rail_bolt_engage, 6.5)
        self.assertLessEqual(rail_bolt_engage, params.M4_INSERT_DEPTH - 1.0)

        # 3D boolean clearance of all table fastener solids across drop-down and flip-up riser modes
        for rail_h, t_thick in ((-140.0, 2.0 * params.IN), (100.0, 0.5 * params.IN)):
            with self.subTest(rail_height=rail_h):
                parts = get_table_mounted_parts(slide_x=0.0, table_thickness=t_thick, rail_height=rail_h, locked=True)
                refs = get_table_reference_solids(slide_x=0.0, table_thickness=t_thick, rail_height=rail_h)
                fasteners = get_table_fastener_solids(slide_x=0.0, rail_height=rail_h, locked=True)
                self.assertNotIn("rack_lock", parts)
                self.assertFalse(any("riser_lock_cap" in k for k in parts))
                for fkey, fwp in fasteners.items():
                    for pkey, pwp in parts.items():
                        self.assertLess(
                            _intersection_volume(fwp, pwp),
                            1e-2,
                            f"Fastener '{fkey}' collides with '{pkey}' at rail_height={rail_h}",
                        )
                    self.assertLess(_intersection_volume(fwp, refs["tabletop"]), 1e-2)
                    self.assertLess(_intersection_volume(fwp, refs["usb_clearance_box"]), 1e-2)

    def test_swivel_pad_regular_m8_nut_clearance_retention_and_stackup(self) -> None:
        """Verify regular M8 hex nut (DIN 934 / ISO 4032) spins freely inside clamp_swivel_pad and is retained."""
        pad = PART_BUILDERS["clamp_swivel_pad"]()
        z_floor = params.CLAMP_SWIVEL_FLOOR_H
        bolt = cq.Workplane("XY").workplane(offset=z_floor + 0.05).circle(4.0).extrude(params.CLAMP_SWIVEL_PAD_H + 5.0)
        keeper_pin = (
            cq.Workplane("YZ")
            .workplane(offset=-12.0)
            .center(params.CLAMP_SWIVEL_KEEPER_Y, params.CLAMP_SWIVEL_KEEPER_Z)
            .circle(1.5)
            .extrude(24.0)
        )

        # Worst-case ISO 4032 regular M8 hex nut height = 6.8 mm (also covers 6.5 mm DIN 934)
        for ang in (0.0, 10.0, 20.0, 30.0):
            with self.subTest(nut_angle_deg=ang):
                nut = (
                    cq.Workplane("XY")
                    .workplane(offset=z_floor + 0.05)
                    .polygon(6, params.M8_NUT_AC)
                    .extrude(6.8)
                    .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), ang)
                )
                self.assertEqual(_intersection_volume(pad, nut), 0.0)
                self.assertEqual(_intersection_volume(pad, bolt), 0.0)
                self.assertEqual(_intersection_volume(keeper_pin, nut), 0.0)
                # Positive axial (45-deg roof) and lateral (keeper pin) retention
                self.assertGreater(_intersection_volume(pad, nut.translate((0.0, 0.0, 2.0))), 5.0)
                self.assertGreater(_intersection_volume(keeper_pin, nut.translate((0.0, 3.0, 0.0))), 5.0)

        # Full M8 x 90 mm clamp screw stackup with regular 6.5 mm M8 bottom lock nut
        exposed_shank = 90.0 - (params.CLAMP_KNOB_H - (params.M8_HEAD_H + 0.5))  # 80.0 mm
        min_table_with_lock_nut = (
            (params.CLAMP_JAW_OPENING + params.CLAMP_BOT_JAW_T + params.M8_NUT_H)
            - exposed_shank
            - params.CLAMP_SWIVEL_FLOOR_H
        )
        max_table = params.CLAMP_JAW_OPENING - params.CLAMP_SWIVEL_PAD_H
        self.assertLessEqual(min_table_with_lock_nut, 0.5 * params.IN)  # <= 12.7 mm (1/2" table)
        self.assertGreaterEqual(max_table, 2.0 * params.IN)             # >= 50.8 mm (2" table)


if __name__ == "__main__":
    unittest.main()
