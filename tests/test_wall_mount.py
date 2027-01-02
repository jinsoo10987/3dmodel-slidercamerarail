"""Automated geometric, bed-fit, interference, USB-clearance, and 165-deg FOV tests."""

from __future__ import annotations

import itertools
import math
import unittest
import cadquery as cq

import params
from export import PART_BUILDERS
from assembly import (
    get_wall_mounted_parts,
    get_camera_reference_solids,
    get_wall_fastener_solids,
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


class TestWallSliderMount(unittest.TestCase):
    def test_all_printable_parts_valid_on_bed_and_fit_h2d(self) -> None:
        """Every printable part must be a single valid solid sitting on Z=0 and fit H2D dual-nozzle bed."""
        self.assertNotIn("rack_lock", PART_BUILDERS)
        self.assertNotIn("rack_lock", get_wall_mounted_parts())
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

    def test_slide_lock_m4x80_stackup_and_3d_clearance(self) -> None:
        """Verify M4x80 (or longer) fully-threaded SHCS + lock_thumb_cap locks carriage without rack_lock."""
        drop_to_floor = params.CARRIAGE_TOP_Z - params.SLIDE_LOCK_POCKET_FLOOR_Z  # 58.0 mm
        self.assertAlmostEqual(drop_to_floor, 58.0, places=3)

        # Shank-first across both 3.5 mm and 4.2 mm cap pockets and screw lengths >= 80 mm ("longer is fine")
        for pocket_d in (params.LOCK_THUMB_CAP_HEAD_DEPTH, 4.2):
            collar = params.LOCK_THUMB_CAP_H - pocket_d  # 8.5 or 7.8 mm
            # Confirm 60 mm screw shank-first would fall short of 58 mm drop
            self.assertLess(60.0 - collar, drop_to_floor)
            for screw_len in (params.SLIDE_LOCK_SCREW_LEN, 85.0, 90.0, 100.0):
                exposed = screw_len - collar
                cap_clear = exposed - drop_to_floor
                self.assertGreaterEqual(
                    cap_clear,
                    13.0,
                    f"M4x{screw_len:.0f} cap bottoms out too close to carriage top ({cap_clear:.1f} mm)",
                )

        # Full 8.0 mm M4 brass insert engagement requires fully-threaded SHCS (threads >= 65 mm)
        min_thread_len = drop_to_floor + params.M4_INSERT_DEPTH
        self.assertLess(min_thread_len, params.SLIDE_LOCK_SCREW_LEN)

        # 3D boolean clearance of M4x80 SHCS against all mounted parts and camera/USB/FOV envelopes
        for locked in (True, False):
            parts = get_wall_mounted_parts(slide_x=0.0, pan_deg=15.0, tilt_deg=15.0, locked=locked)
            refs = get_camera_reference_solids(slide_x=0.0, pan_deg=15.0, tilt_deg=15.0)
            screw = get_wall_fastener_solids(slide_x=0.0, locked=locked)["slide_lock_m4x80"]
            for name, wp in parts.items():
                self.assertLess(
                    _intersection_volume(screw, wp),
                    1e-2,
                    f"M4x80 slide lock collides with '{name}' (locked={locked})",
                )
            for ref_key in ("uneekor_bracket", "camera_body", "fisheye_lens", "usb_clearance_box", "fisheye_fov_cone"):
                self.assertLess(
                    _intersection_volume(screw, refs[ref_key]),
                    1e-2,
                    f"M4x80 slide lock encroaches into '{ref_key}' (locked={locked})",
                )

    def test_pinion_retainer_m3x10_and_flipped_teks_washer(self) -> None:
        """Verify M3x10 SHCS + flipped Teks 5/8\" bonded washer retains pinion_knob cleanly without binding."""
        relief_depth = 9.5  # carriage.py retain_screw_relief depth from PINION_RETAIN_BOSS_Y (27.35 mm)
        insert_len = 5.0    # Kadrick M3 x 5 mm brass insert

        for washer_t in (params.TEKS_WASHER_T_MIN, params.TEKS_WASHER_T, params.TEKS_WASHER_T_MAX):
            reach_10 = params.PINION_RETAIN_SCREW_LEN - washer_t
            self.assertGreaterEqual(reach_10, insert_len + 1.5, f"M3x10 reach too short ({reach_10:.2f} mm)")
            self.assertLessEqual(reach_10, relief_depth - 1.5, f"M3x10 bottoms out in 9.5 mm relief ({reach_10:.2f} mm)")

        # Longer M3x12 also fits across nominal-to-uncompressed Teks washer thickness
        for washer_t in (params.TEKS_WASHER_T, params.TEKS_WASHER_T_MAX):
            self.assertLessEqual(12.0 - washer_t, relief_depth)

        # Radial geometry: +0.8 mm shift within 4.9 mm washer ID on 3.0 mm M3 shank clears Ø 28 mm knob
        max_shift = 0.5 * (params.TEKS_WASHER_ID - 3.0)
        self.assertLessEqual(params.PINION_TEKS_RADIAL_SHIFT, max_shift)
        washer_r = 0.5 * params.TEKS_WASHER_OD
        knob_r = 0.5 * params.PINION_KNOB_D
        rim_r = 0.5 * params.PINION_KNOB_RIM_D
        washer_inner_r = (params.PINION_RETAIN_R + params.PINION_TEKS_RADIAL_SHIFT) - washer_r
        self.assertGreater(washer_inner_r, knob_r + 0.1, "Flipped Teks washer rubs pinion fluted grip")
        self.assertGreaterEqual(rim_r - washer_inner_r, 3.0, "Flipped Teks washer overlap on pinion rim < 3.0 mm")

        # Axial running gap between carriage boss (27.35 mm) and pinion retaining rim (27.00 mm)
        rim_front_y = params.PINION_GEAR_Y_MIN + 20.5
        self.assertAlmostEqual(params.PINION_RETAIN_BOSS_Y - rim_front_y, 0.35, places=2)

        # 3D boolean clearance of flipped Teks washer + M3x10 SHCS against carriage, pinion_knob & USB corridor
        parts = get_wall_mounted_parts(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0, locked=True)
        refs = get_camera_reference_solids(slide_x=0.0, pan_deg=0.0, tilt_deg=0.0)
        fasteners = get_wall_fastener_solids(slide_x=0.0, locked=True)
        for fkey in ("pinion_teks_washer_steel", "pinion_teks_washer_rubber", "pinion_m3x10"):
            for pkey in ("carriage", "pinion_knob"):
                self.assertLess(
                    _intersection_volume(fasteners[fkey], parts[pkey]),
                    1e-2,
                    f"'{fkey}' collides with '{pkey}'",
                )
            self.assertLess(_intersection_volume(fasteners[fkey], refs["usb_clearance_box"]), 1e-2)

    def test_remaining_shared_fastener_lengths(self) -> None:
        """Verify gib, end_stop, pan/tilt, and 1/4\"-20 camera bolt lengths all have ample engagement."""
        # Gib: carriage lower jaw wall = 8.8 mm (-44.0 to -35.2); M3x10/12 reaches dimpled gib cleanly
        gib_wall = -35.2 - params.CARRIAGE_BOT_Z  # 8.8 mm
        self.assertGreaterEqual(10.0 - gib_wall, 1.0)
        self.assertGreaterEqual(12.0 - gib_wall, 3.0)

        # End stop: flange web = 6.0 - 3.2 = 2.8 mm; M3x8 fits 5.5 mm blind rail pocket (M3x10 uses washers)
        es_web = params.END_STOP_THICK - params.M3_HEAD_H
        self.assertGreaterEqual(8.0 - es_web, 4.5)
        self.assertLessEqual(8.0 - es_web, params.M3_INSERT_DEPTH)

        # Pan & tilt pivots/locks: M4x12 (or M4x14) + 0.8 mm M4 flat washer into 8.5 mm Kadrick M4x8 pockets
        washer_m4 = 0.8
        for screw_len in (12.0, 14.0):
            pan_engage = screw_len - params.PT_BASE_THICK - washer_m4
            tilt_engage = screw_len - params.CRADLE_WALL_THICK - washer_m4
            self.assertGreaterEqual(pan_engage, 5.0)
            self.assertLessEqual(pan_engage, params.M4_INSERT_DEPTH - 0.8)
            self.assertGreaterEqual(tilt_engage, 5.0)
            self.assertLessEqual(tilt_engage, params.PT_CHEEK_INSERT_DEPTH - 0.5)

        # 1/4"-20 x 3/8" camera bolt through 5.5 mm cradle cheek into 6.0 mm bracket
        cam_bolt_engage = 0.375 * params.IN - params.CAM_CRADLE_MOUNT_WALL
        self.assertGreaterEqual(cam_bolt_engage, 3.8)
        self.assertLessEqual(cam_bolt_engage, params.CAM_BRACKET_T - 1.0)


if __name__ == "__main__":
    unittest.main()
