"""Automated geometric, bed-fit, interference, USB-clearance, and 165-deg FOV tests."""

from __future__ import annotations

import itertools
import math
import unittest
import cadquery as cq

import params
from export import PART_BUILDERS
from assembly import get_wall_mounted_parts, get_camera_reference_solids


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


class TestWallSliderMount(unittest.TestCase):
    def test_all_printable_parts_valid_on_bed_and_fit_h2d(self) -> None:
        """Every printable part must be a single valid solid sitting on Z=0 and fit H2D dual-nozzle bed."""
        dual_xy = sorted((params.BED_DUAL_X, params.BED_DUAL_Y))
        for name, builder in PART_BUILDERS.items():
            with self.subTest(part=name):
                wp = builder()
                solids = wp.solids().vals()
                self.assertEqual(len(solids), 1, f"{name} produced {len(solids)} disconnected solids")
                self.assertTrue(wp.val().isValid(), f"{name} is not a valid B-rep solid")
                self.assertGreater(wp.val().Volume(), 10.0, f"{name} has suspiciously small volume")

                bb = wp.val().BoundingBox()
                self.assertAlmostEqual(bb.zmin, 0.0, places=3, msg=f"{name} does not sit on Z=0")
                part_xy = sorted((bb.xlen, bb.ylen))
                self.assertLessEqual(part_xy[0], dual_xy[0], f"{name} exceeds H2D dual-nozzle X/Y")
                self.assertLessEqual(part_xy[1], dual_xy[1], f"{name} exceeds H2D dual-nozzle X/Y")
                self.assertLessEqual(bb.zlen, params.BED_DUAL_Z, f"{name} exceeds H2D dual-nozzle Z")

                if name == "rail_wall":
                    expected_len = params.WALL_RAIL_TEETH * math.pi * params.GEAR_MODULE
                    self.assertAlmostEqual(bb.xlen, expected_len, delta=0.05)

    def test_rear_table_rail_also_fits_h2d_dual_nozzle_bed(self) -> None:
        """Verify parameterized make_rail(TABLE_RAIL_TEETH=62) stays < 300 mm for Phase 2 reuse."""
        from parts.rail import make_rail

        rear_rail = make_rail(num_teeth=params.TABLE_RAIL_TEETH)
        self.assertTrue(rear_rail.val().isValid())
        bb = rear_rail.val().BoundingBox()
        self.assertLess(bb.xlen, params.BED_DUAL_X)

    def test_no_part_to_part_collisions_across_travel_and_aim(self) -> None:
        """All mounted printed parts must have zero 3D interference across travel and +/-15 deg pan/tilt."""
        # Test center and +/-18 rack pitches (+/-84.8 mm travel) in locked & unlocked states
        pitch = params.RACK_PITCH
        test_poses = [
            (0.0, 0.0, 0.0, True),
            (-18.0 * pitch, 15.0, 15.0, True),
            (18.0 * pitch, -15.0, -15.0, True),
            (9.5 * pitch, 15.0, -15.0, False),  # half-pitch unlocked sliding pose!
            (-9.5 * pitch, -15.0, 15.0, False),
        ]
        for slide_x, pan_deg, tilt_deg, locked in test_poses:
            with self.subTest(slide_x=round(slide_x, 2), pan=pan_deg, tilt=tilt_deg, locked=locked):
                parts = get_wall_mounted_parts(
                    slide_x=slide_x,
                    pan_deg=pan_deg,
                    tilt_deg=tilt_deg,
                    locked=locked,
                )
                for (n1, p1), (n2, p2) in itertools.combinations(parts.items(), 2):
                    vol = _intersection_volume(p1, p2)
                    self.assertLess(
                        vol,
                        1e-2,
                        f"Collision ({vol:.4f} mm^3) between '{n1}' and '{n2}' at "
                        f"slide_x={slide_x:.2f}, pan={pan_deg}, tilt={tilt_deg}, locked={locked}",
                    )

    def test_camera_fit_usb_50mm_clearance_and_165_deg_fisheye_fov(self) -> None:
        """No printed part may collide with the camera, block >=50 mm rear USB space, or enter the 85-deg FOV cone."""
        aim_extremes = [
            (0.0, 0.0, 0.0),
            (0.0, 15.0, 15.0),
            (0.0, 15.0, -15.0),
            (0.0, -15.0, 15.0),
            (0.0, -15.0, -15.0),
            (-18.0 * params.RACK_PITCH, -15.0, 0.0),
            (18.0 * params.RACK_PITCH, 15.0, 0.0),
        ]
        for slide_x, pan_deg, tilt_deg in aim_extremes:
            with self.subTest(slide_x=round(slide_x, 1), pan=pan_deg, tilt=tilt_deg):
                parts = get_wall_mounted_parts(
                    slide_x=slide_x,
                    pan_deg=pan_deg,
                    tilt_deg=tilt_deg,
                    locked=True,
                )
                refs = get_camera_reference_solids(
                    slide_x=slide_x,
                    pan_deg=pan_deg,
                    tilt_deg=tilt_deg,
                )
                for part_name, part_wp in parts.items():
                    for ref_key in ("uneekor_bracket", "camera_body", "fisheye_lens", "usb_clearance_box", "fisheye_fov_cone"):
                        vol = _intersection_volume(part_wp, refs[ref_key])
                        self.assertLess(
                            vol,
                            1e-2,
                            f"Part '{part_name}' encroaches ({vol:.4f} mm^3) into '{ref_key}' at "
                            f"slide_x={slide_x:.1f}, pan={pan_deg}, tilt={tilt_deg}",
                        )

    def test_rack_lock_m4x30_and_captured_nut_stackup(self) -> None:
        """Verify M4x30 SHCS + glued M4 hex nut (~1.5 turns on tip) fits original carriage (+13.2 ceiling)."""
        screw_len = 30.0
        nut_engage = 1.05  # ~1.5 turns of M4 (0.7 mm pitch) -> 2.15 mm nut below tip, 32.15 mm overall
        eff_len = screw_len + (params.M4_NUT_H - nut_engage)  # 32.15 mm from head underside to nut bottom
        nut_ac = params.M4_NUT_AF / math.cos(math.radians(30.0))  # 8.083 mm across corners
        self.assertGreaterEqual(
            params.PAWL_NUT_POCKET_W,
            nut_ac + 0.6,
            "Pawl nut pocket too narrow for free M4 hex nut rotation",
        )
        self.assertGreaterEqual(
            params.PAWL_NUT_POCKET_H,
            params.M4_NUT_H + 0.2,
            "Pawl nut pocket too short for M4 hex nut",
        )

        # Nut pocket vertical bounds when locked
        nut_ceil_locked = params.PAWL_TOP_Z_LOCKED - params.PAWL_SHANK_NECK_H
        nut_floor_locked = nut_ceil_locked - params.PAWL_NUT_POCKET_H
        # Locked: glued nut bears down on nut_floor_locked -> screw head clears carriage top (+38.0 mm)
        head_bot_locked = nut_floor_locked + eff_len
        self.assertGreaterEqual(
            head_bot_locked,
            params.CARRIAGE_TOP_Z + 0.35,
            "M4x30 screw head bottoms out on original carriage before locking pawl",
        )
        # Unlocked: top of nut lifts pawl by PAWL_LIFT_TRAVEL, clearing rack tips and staying below +13.2 ceiling
        nut_bot_unlocked = (nut_ceil_locked + params.PAWL_LIFT_TRAVEL) - params.M4_NUT_H
        head_bot_unlocked = nut_bot_unlocked + eff_len
        insert_bot = params.CARRIAGE_TOP_Z - params.M4_INSERT_DEPTH
        self.assertLessEqual(nut_bot_unlocked, insert_bot - 15.0, "M4x30 loses brass insert engagement when lifted")
        self.assertGreater(head_bot_unlocked, params.CARRIAGE_TOP_Z)
        # Unlocked pawl must stay clear of original carriage pocket ceiling (+13.2 mm) and lift teeth above rack tips
        self.assertLessEqual(
            params.PAWL_TOP_Z_LOCKED + params.PAWL_LIFT_TRAVEL,
            params.PAWL_POCKET_TOP_Z - 0.25,
        )
        self.assertGreaterEqual(
            params.RACK_PITCH_Z + params.PAWL_LIFT_TRAVEL,
            params.RACK_TIP_Z + 0.35,
            "Unlocked pawl teeth do not clear rack tips",
        )


if __name__ == "__main__":
    unittest.main()
