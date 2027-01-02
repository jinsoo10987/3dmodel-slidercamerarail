"""Shared parametric dimensions, tolerances, and hardware sizes (all units in mm).

Read AGENTS.md before changing values. Every printable part module imports its
shared dimensions from here so tuning a fit clearance or insert size updates
the entire assembly consistently.
"""

from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Unit conversions & Bambu Lab H2D build volume
# ---------------------------------------------------------------------------
IN = 25.4

BED_SINGLE_X = 325.0
BED_SINGLE_Y = 320.0
BED_SINGLE_Z = 325.0

BED_DUAL_X = 300.0
BED_DUAL_Y = 320.0
BED_DUAL_Z = 320.0

NOZZLE_D = 0.4
MIN_WALL = 1.6  # 4 perimeters at 0.4 mm nozzle

PLATE_BED_MARGIN = 3.5  # fits 292.17 mm rail_table inside 300 mm H2D dual-nozzle bed
PLATE_PART_GAP = 4.0    # minimum XY spacing between neighboring objects on a build plate

# ---------------------------------------------------------------------------
# 3D-printing fit clearances (PLA / PETG on Bambu Lab H2D)
# ---------------------------------------------------------------------------
CLEAR_SLIDE = 0.28    # per-side sliding clearance (dovetail & pawl guide)
CLEAR_RUNNING = 0.20  # per-side smooth rotational journal clearance
CLEAR_LOOSE = 0.40    # added to nominal bolt diameter for free clearance holes
CLEAR_PRESS = -0.05   # press-fit interference

# ---------------------------------------------------------------------------
# Fasteners & brass heat-set inserts (Kadrick 520-pc M2/M3/M4/M5 kit)
# ---------------------------------------------------------------------------
# #8 (approx M4.2) pan/washer-head wood screw into 3/4" (19 mm) OSB
OSB_THICKNESS = 0.75 * IN  # 19.05 mm
WALL_SCREW_D = 4.8
WALL_SCREW_CBORE_D = 9.6
WALL_SCREW_CBORE_DEPTH = 3.2
WALL_SCREW_COUNT = 4

# M3 hardware & heat-set inserts (Kadrick M3 x 5mm(H): knurl OD 4.5 mm, pilot OD 3.9 mm)
M3_INSERT_D = 4.0
M3_INSERT_DEPTH = 5.5
M3_CLEAR_D = 3.4
M3_HEAD_D = 6.2
M3_HEAD_H = 3.2
M3_WASHER_D = 9.0  # legacy M3 fender washer size (replaced by flipped Teks 5/8" bonded washer)

# Teks 5/8" Bonded Sealing Washer (#9/#10, galvanized steel + vulcanized EPDM rubber, e.g. Teks #21270)
# Used flipped on pinion_knob (steel toward rim, rubber under M3x10 head) and rubber-inward on rear risers.
TEKS_WASHER_OD = 0.625 * IN   # 15.875 mm (5/8 in)
TEKS_WASHER_ID = 4.9          # ~4.8-5.0 mm nominal hole for #9/#10 screws
TEKS_WASHER_STEEL_T = 0.9     # galvanized conical steel backing thickness
TEKS_WASHER_RUBBER_T = 1.9    # compressed EPDM sealing layer thickness
TEKS_WASHER_T = TEKS_WASHER_STEEL_T + TEKS_WASHER_RUBBER_T  # 2.8 mm nominal compressed height
TEKS_WASHER_T_MIN = 2.2       # heavily compressed lower bound for bottom-out checks
TEKS_WASHER_T_MAX = 3.3       # uncompressed upper bound for min-engagement checks

# M4 hardware & heat-set inserts (Kadrick M4 x 8mm(H): knurl OD 5.5 mm, pilot OD 5.0 mm)
M4_INSERT_D = 5.1
M4_INSERT_DEPTH = 8.5
M4_CLEAR_D = 4.4
M4_PIVOT_D = 4.25
M4_HEAD_D = 7.6
M4_HEAD_H = 4.2
M4_WASHER_D = 9.4
M4_NUT_AF = 7.0     # across flats
M4_NUT_H = 3.2

# M8 clamp screw, hex nut & flat washer (for wide-range table C-clamp)
M8_CLEAR_D = 8.6
M8_NUT_AF = 13.0
M8_NUT_AC = M8_NUT_AF / math.cos(math.radians(30.0))  # 15.01 mm across corners
M8_NUT_H = 6.5
M8_HEAD_AF = 13.0
M8_HEAD_H = 5.5
M8_WASHER_OD = 16.0
M8_WASHER_T = 1.6

# 1/4"-20 UNC camera mounting bolt / D-ring thumbscrew
CAM_BOLT_NOMINAL_D = 0.25 * IN  # 6.35 mm
CAM_BOLT_CLEAR_D = 6.8
CAM_BOLT_CBORE_D = 15.0
CAM_CRADLE_MOUNT_WALL = 5.5  # ~4.0-4.5 mm thread engagement with 3/8" bolt (# UNVERIFIED)

# ---------------------------------------------------------------------------
# Uneekor Swing Optix camera & fisheye lens clearance envelope (# UNVERIFIED)
# ---------------------------------------------------------------------------
CAM_BODY_W = 29.0       # square cross-section width (# UNVERIFIED: standard 29 mm cube)
CAM_BODY_H = 29.0       # square cross-section height (# UNVERIFIED)
CAM_BODY_L = 30.0       # front-to-back housing length (# UNVERIFIED)

CAM_BRACKET_LEN = 27.0  # Uneekor 1/4"-20 plate length along body (# UNVERIFIED)
CAM_BRACKET_W = 20.0    # Uneekor 1/4"-20 plate width (# UNVERIFIED)
CAM_BRACKET_T = 6.0     # Uneekor 1/4"-20 plate thickness (# UNVERIFIED)

FISHEYE_D = 38.0        # 2.5 mm CS-mount fisheye outer diameter (# UNVERIFIED)
FISHEYE_L = 28.0        # protruding length including CS-mount neck (# UNVERIFIED)
FISHEYE_FOV_HALF_DEG = 85.0  # conservative cone check for ~165 deg diagonal FOV

TELEPHOTO_D = 40.0      # 3.1-8.6 mm zoom barrel diameter (# UNVERIFIED)
TELEPHOTO_THUMB_R = 8.0 # radial allowance for zoom/aperture/focus lock screws (# UNVERIFIED)
TELEPHOTO_L = 50.0      # zoom lens protruding length (# UNVERIFIED)

USB_REAR_CLEARANCE = 50.0  # min unobstructed space behind camera rear panel (# UNVERIFIED)

# ---------------------------------------------------------------------------
# Rack & pinion gear parameters (shared by wall & rear table sliders)
# ---------------------------------------------------------------------------
GEAR_MODULE = 1.5
PRESSURE_ANGLE_DEG = 20.0
RACK_PITCH = math.pi * GEAR_MODULE              # 4.712389 mm
GEAR_ADDENDUM = 1.0 * GEAR_MODULE               # 1.500 mm
GEAR_DEDENDUM = 1.25 * GEAR_MODULE              # 1.875 mm
GEAR_TOOTH_DEPTH = GEAR_ADDENDUM + GEAR_DEDENDUM  # 3.375 mm

GEAR_BACKLASH = 0.16   # running mesh backlash between printed pinion and rack
PAWL_BACKLASH = 0.04   # tight wedge fit for rack_lock pawl teeth

RACK_FACE_WIDTH = 10.0
PINION_FACE_WIDTH = 9.0  # 0.5 mm axial clearance on each side inside 10 mm pocket

PINION_TEETH = 18
PINION_PITCH_R = 0.5 * GEAR_MODULE * PINION_TEETH  # 13.500 mm (27.0 mm pitch dia)
PINION_TIP_R = PINION_PITCH_R + GEAR_ADDENDUM      # 15.000 mm (30.0 mm tip dia)
PINION_ROOT_R = PINION_PITCH_R - GEAR_DEDENDUM     # 11.625 mm (23.25 mm root dia)

PAWL_TEETH = 3

WALL_RAIL_TEETH = 54
WALL_RAIL_LEN = WALL_RAIL_TEETH * RACK_PITCH    # 254.469 mm (10.02 in)

TABLE_RAIL_TEETH = 62
TABLE_RAIL_LEN = TABLE_RAIL_TEETH * RACK_PITCH  # 292.168 mm (11.50 in, even count -> center lock at x=0)

COUPON_RAIL_TEETH = 8
COUPON_RAIL_LEN = COUPON_RAIL_TEETH * RACK_PITCH  # 37.699 mm

# ---------------------------------------------------------------------------
# Rail cross-section (mounted coords: X along rail, Y out from wall, Z up)
# ---------------------------------------------------------------------------
RAIL_HEIGHT = 62.0          # Z in [-31, +31]
RAIL_DEPTH = 16.0           # Y in [0, 16]
RAIL_BACK_T = 6.0           # solid backplate Y in [0, 6]
RAIL_NECK_Y = 4.0           # vertical base before 45 deg dovetail flare
RAIL_DOVE_FLARE = 8.0       # 45 deg flare from Y=4..12 (Z expands by +/-8 mm)
RAIL_NECK_HALF_H = 0.5 * RAIL_HEIGHT - RAIL_DOVE_FLARE  # 23.0 mm (46 mm neck)
RAIL_POCKET_HALF_H = 20.0   # central pocket Z in [-20, +20], Y in [6, 16]

# Rack sits on the lower wall of the central pocket (teeth pointing +Z)
RACK_ROOT_Z = -RAIL_POCKET_HALF_H               # -20.000 mm
RACK_PITCH_Z = RACK_ROOT_Z + GEAR_DEDENDUM      # -18.125 mm
RACK_TIP_Z = RACK_PITCH_Z + GEAR_ADDENDUM       # -16.625 mm

# Pinion center Z in mounted wall coordinates
PINION_CENTER_Z = RACK_PITCH_Z + PINION_PITCH_R  # -4.625 mm

# End-stop mounting inserts in the rail's solid upper/lower dovetail beams
END_STOP_THICK = 6.0
END_STOP_PLUG_DEPTH = 3.0
END_STOP_SCREW_Z = 25.5
END_STOP_SCREW_Y = 10.5

# ---------------------------------------------------------------------------
# Carriage, gib, pinion knob & rack-lock pawl dimensions
# ---------------------------------------------------------------------------
CARRIAGE_LEN = 76.0          # X in [-38, +38]
CARRIAGE_WALL_GAP = 1.4      # Y clearance off rough OSB wall surface
CARRIAGE_FRONT_Y = 23.0      # outer front face of carriage body
CARRIAGE_TOP_Z = 38.0        # top of carriage body
CARRIAGE_BOT_Z = -44.0       # bottom of lower gib-housing jaw

# 45 deg tapered gib strip in lower carriage jaw
GIB_LEN = CARRIAGE_LEN - 2.0  # 74.0 mm
GIB_SCREW_Z_POS = -35.5       # center of M3 gib pocket interface
GIB_SCREW_COUNT = 3

# Pinion knob geometry (1-piece drop-in from front, retained by M3 washer clip)
PINION_X = -19.0
PINION_GEAR_Y_MIN = RAIL_BACK_T + 0.5          # 6.5 mm
PINION_JOURNAL_D = 30.6                        # larger than 30.0 mm gear tip dia
PINION_BORE_D = PINION_JOURNAL_D + 2.0 * CLEAR_RUNNING  # 31.0 mm
PINION_KNOB_D = 28.0                           # fluted finger grip dia
PINION_KNOB_RIM_D = 35.0                       # retaining flange dia
PINION_KNOB_RIM_H = 1.8                        # vertical rim above 2.2 mm 45-deg flare
PINION_KNOB_H = 9.0                            # fluted grip extending past rim
PINION_RETAIN_R = 0.5 * PINION_KNOB_RIM_D + 3.8  # 21.3 mm above pinion center
PINION_RETAIN_BOSS_Y = 27.35                     # front face of carriage pinion-retainer boss
PINION_RETAIN_WASHER_D = TEKS_WASHER_OD          # flipped Teks 5/8" (15.875 mm) bonded sealing washer
PINION_RETAIN_SCREW_LEN = 10.0                   # M3 x 10 mm SHCS through flipped Teks washer
PINION_TEKS_RADIAL_SHIFT = 0.8                   # upward +Z shift within 4.9 mm washer ID on M3 shank

# Direct carriage slide-lock screw (M4 x 80 mm fully-threaded SHCS + lock_thumb_cap, no 3-tooth pawl)
# Carriage pocket geometry preserved to match already-printed parts; screw drops 58.0 mm from +38.0 to -20.0.
PAWL_X = 5.0 * RACK_PITCH                      # 23.5619 mm
PAWL_WIDTH = PAWL_TEETH * RACK_PITCH - 0.34    # 13.80 mm
PAWL_SLOT_WIDTH = PAWL_WIDTH + 2.0 * 0.20      # 14.20 mm carriage slot width
PAWL_GEAR_Y_MIN = RAIL_BACK_T + 0.5            # 6.5 mm
PAWL_GEAR_Y_MAX = PAWL_GEAR_Y_MIN + PINION_FACE_WIDTH  # 15.5 mm
PAWL_FRONT_Y_MAX = 26.5                        # carriage boss front pocket reference
PAWL_TOP_Z_LOCKED = 11.0                       # legacy pawl constant
PAWL_LIFT_TRAVEL = 1.90                        # legacy pawl constant
PAWL_POCKET_TOP_Z = 13.2                       # printed carriage pocket ceiling
PAWL_SCREW_Y = 21.5                            # in front of rail (Y > 16.0)
PAWL_SHANK_NECK_H = 1.25                       # legacy pawl constant
PAWL_NUT_POCKET_W = 9.0                        # legacy pawl constant
PAWL_NUT_POCKET_H = 3.45                       # legacy pawl constant

LOCK_THUMB_CAP_D = 20.0
LOCK_THUMB_CAP_H = 12.0
LOCK_THUMB_CAP_HEAD_DEPTH = 3.5                # 8.5 mm collar under M4 SHCS head (shank-first)
SLIDE_LOCK_SCREW_LEN = 80.0                    # M4 x 80 mm fully-threaded SHCS (longer >= 80 mm fine)
SLIDE_LOCK_POCKET_FLOOR_Z = -RAIL_POCKET_HALF_H  # -20.0 mm (58.0 mm below CARRIAGE_TOP_Z = +38.0)
SLIDE_LOCK_LIFT_TRAVEL = 2.0                   # ~3 turns unscrewed when unlocked

# ---------------------------------------------------------------------------
# 2-axis pan/tilt knuckle & direct 1/4"-20 portrait camera cradle
# ---------------------------------------------------------------------------
PAN_TILT_MAX_DEG = 15.0

# Pan shelf projecting from lower-right carriage front (X in [+4.0, +38.0])
PAN_PIVOT_X = 21.0
PAN_PIVOT_Y = 37.5           # clears pawl boss (Y<=29) by 1.0 mm and gives >53 mm rear USB space
PAN_ARC_R = 18.0             # pan lock screw at Y = 37.5 + 18.0 = 55.5 mm
PAN_SHELF_TOP_Z = -18.0
PAN_SHELF_THICK = 10.5       # keeps 2.0 mm solid floor beneath 8.5 mm Kadrick M4x8 pockets

# Pan/tilt L-knuckle (outer +X cheek mates flush to already-printed camera_cradle +X face)
PT_BASE_THICK = 6.0          # Z_wall in [-18.0, -12.0], clears cradle tilt ear at all angles
CRADLE_INNER_DX = 11.0       # -X inner bracket face of camera_cradle (unchanged: X_local in [11.0, 16.5])
PT_CHEEK_INNER_DX = CRADLE_INNER_DX + CAM_CRADLE_MOUNT_WALL  # 16.5 mm (-X mating face of pan_tilt cheek)
PT_CHEEK_THICK = 10.0        # X_local in [+16.5, +26.5] (100% clear of 50 mm rear USB box at X <= +4.5)
PT_CHEEK_OUTER_DX = PT_CHEEK_INNER_DX + PT_CHEEK_THICK       # 26.5 mm (+X outer face of pan_tilt cheek)
PT_CHEEK_INSERT_DEPTH = M4_INSERT_DEPTH  # 8.5 mm for Kadrick M4 x 8mm(H) (leaves 1.5 mm solid outer wall)
TILT_PIVOT_DY = 32.5         # Y = 37.5 + 32.5 = 70.0 mm
TILT_PIVOT_Z = 13.5          # Z = 13.5 mm (31.5 mm above pan shelf top, clears pan base at +/-15 deg tilt)
TILT_ARC_R = 16.0            # tilt lock arc below tilt pivot (Z = -2.5 mm)

# Camera cradle (flat +X face mates to -X face of pan_tilt cheek; holds Uneekor bracket on -X side -> 90 deg left roll)
CRADLE_WALL_THICK = CAM_CRADLE_MOUNT_WALL  # 5.5 mm (X_local in [+11.0, +16.5])
CAM_BOLT_DY_FROM_TILT = 39.0               # Y = 64.0 + 39.0 = 103.0 mm
CAM_BOLT_DZ_FROM_TILT = -3.5               # Z = 8.0 mm
# With camera centered on bolt at Y=103.0, rear face is at Y = 103.0 - 15.0 = 88.0 mm
# -> 88.0 - 36.0 (pinion knob front) = 52.0 mm >= 50.0 mm unobstructed USB clearance!
CRADLE_LIP_HEIGHT = 3.2
CRADLE_LIP_CLEAR = 0.30      # per-side anti-twist clearance around 29 mm cube
CRADLE_FRONT_SETBACK = 6.0   # anti-twist walls stop 6 mm behind front camera face

# ---------------------------------------------------------------------------
# Phase 2: Rear table-clamped mount (~1 ft / 63T rail + 2x C-clamps + 2x risers)
# ---------------------------------------------------------------------------
TABLE_RAIL_SCREW_Z2 = -7.0   # secondary anti-twist M4 rail hole (14 mm below +7.0 primary hole)

# Wide-range screw C-clamp (tabletop surface at Z = 0, edge at Y = 0, table extends -Y)
CLAMP_JAW_OPENING = 68.0     # raw throat opening -> 10..55 mm range with 13 mm captive-M8-nut swivel foot
CLAMP_THROAT_BITE = 52.0     # inward bite onto tabletop (-Y)
CLAMP_WIDTH = 34.0           # X_local width ([-17, +17])
CLAMP_SPINE_T = 18.0         # Y in [+5.5, +23.5] outside front table edge
CLAMP_SPINE_OUT_Y = 23.5     # 3230.00 mm^2 front vertical mounting face (95 x 34 mm)
CLAMP_KEY_DEPTH = 3.0        # vertical 45-deg alignment keyway depth into front spine
CLAMP_KEY_OUTER_W = 18.4     # outer groove width at Y = +23.5 mm
CLAMP_KEY_INNER_W = 12.4     # inner groove floor width at Y = +20.5 mm
CLAMP_SPINE_INSERT_ZS = (2.0, -38.0, -72.0)  # 3x M4 brass inserts for full overlap range
CLAMP_TOP_JAW_T = 15.0       # Z in [+2, +17] above 2 mm top pad recess
CLAMP_BOT_JAW_T = 18.0       # Z in [-86, -68] housing captured M8 nut
CLAMP_PAD_RECESS = 2.0
CLAMP_SCREW_Y = -28.0        # M8 screw centerline (centered in jaw bite)

CLAMP_KNOB_D = 44.0
CLAMP_KNOB_H = 16.0
CLAMP_SWIVEL_PAD_D = 32.0
CLAMP_SWIVEL_PAD_H = 13.0
CLAMP_SWIVEL_BOSS_D = 25.0
CLAMP_SWIVEL_BASE_H = 3.6
CLAMP_SWIVEL_FLOOR_H = 2.2
CLAMP_SWIVEL_NUT_POCKET_D = 15.8  # 0.4 mm radial clearance around 15.01 mm AC regular M8 nut
CLAMP_SWIVEL_NUT_POCKET_H = 7.0   # clears both 6.5 mm DIN 934 and 6.8 mm ISO 4032 regular M8 nuts
CLAMP_SWIVEL_NECK_D = 9.0         # free-running clearance around M8 bolt shank
CLAMP_SWIVEL_KEEPER_D = M3_CLEAR_D
CLAMP_SWIVEL_KEEPER_Y = 9.8       # sits outside R=7.51 mm spinning nut corners across +Y slot mouth
CLAMP_SWIVEL_KEEPER_Z = 5.7       # mid-height of Z=2.2..9.2 mm nut chamber

# Reversible edge-printed adjustable slotted riser (attaches to 3230 mm^2 front spine face)
RISER_BAR_LEN = 270.0        # < 300 mm H2D dual-nozzle bed; reversible up/down (-245..+185 mm)
RISER_WIDTH = 28.0           # X_local in [-14, +14] (uniform width -> 0 overhangs when printed flat)
RISER_BAR_T = 13.0           # Y in [+23.5, +36.5]
RISER_HEAD_STANDOFF = 15.0   # steps rail head forward to +51.5 mm (leaves 2.7 mm clear behind rail for lock caps)
RISER_HEAD_LEN = 34.0        # L in [0, 34] rail mounting head
RISER_RAIL_CENTER_L = 17.0   # center of symmetric +/-7.0 mm M4 rail-mounting inserts
RISER_SLOT_L_MIN = 36.0
RISER_SLOT_L_MAX = 260.0
RISER_SLOT_CBORE_D = 9.8
RISER_SLOT_CBORE_DEPTH = 3.2
RISER_LOCK_SCREW_LEN = 25.0  # M4 x 25 mm SHCS + Teks 5/8" bonded sealing washer (no thumb cap)
RISER_RAIL_BACK_Y = CLAMP_SPINE_OUT_Y + RISER_BAR_T + RISER_HEAD_STANDOFF  # +51.5 mm
TABLE_RISER_DEFAULT_Z = -140.0  # default drop-down height for tables > 3.6 ft (range -245..+185 mm)
RISER_OUTER_X = 0.5 * (TABLE_RAIL_LEN - 64.0)  # 116.4405 mm (exact outer rail_table screw X)
