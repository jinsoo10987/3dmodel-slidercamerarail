"""Wide-range (10-55 mm) screw C-clamp, knob, captive regular-M8-nut swivel foot, and TPU grip pads.

`make_table_clamp()` print orientation (sitting flat on XY plane, Z = 0):
- Lies flat on its side (`Z_print = 0 .. 34.0 mm`) so continuous PLA/PETG perimeters
  wrap around the entire C-frame throat for maximum clamping strength without layer pull-out.
- `X_print = Y_table` (spine at +2..+20 mm outside table edge; jaws reach -52 mm over table).
- `Y_print = Z_table` (`0` = tabletop top surface; `+17` = top mounting deck; `-68..-86` = lower jaw).
"""

from __future__ import annotations

import math
import cadquery as cq

import params


def _teardrop_xz(radius: float) -> list[tuple[float, float]]:
    """2D hole profile in (X_print, Z_print) with 45-deg teardrop roof pointing +Z_print."""
    pts: list[tuple[float, float]] = []
    steps = 24
    start_ang = math.radians(135.0)
    end_ang = math.radians(405.0)
    for i in range(steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / steps)
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    pts.append((0.0, radius * math.sqrt(2.0)))
    return pts


def make_table_clamp(**overrides) -> cq.Workplane:
    """Build the wide-range 10-68 mm C-clamp body with 4x M4 riser inserts and captured M8 nut slot."""
    cfg = {
        "jaw_opening": params.CLAMP_JAW_OPENING,
        "throat_bite": params.CLAMP_THROAT_BITE,
        "width": params.CLAMP_WIDTH,
        "spine_t": params.CLAMP_SPINE_T,
        "top_jaw_t": params.CLAMP_TOP_JAW_T,
        "bot_jaw_t": params.CLAMP_BOT_JAW_T,
        "pad_recess": params.CLAMP_PAD_RECESS,
        "screw_y": params.CLAMP_SCREW_Y,
        "key_depth": params.CLAMP_KEY_DEPTH,
        "key_outer_w": params.CLAMP_KEY_OUTER_W,
        "key_inner_w": params.CLAMP_KEY_INNER_W,
        "spine_insert_zs": params.CLAMP_SPINE_INSERT_ZS,
        "m4_insert_d": params.M4_INSERT_D,
        "m4_insert_depth": params.M4_INSERT_DEPTH,
        "m8_clear_d": params.M8_CLEAR_D,
        "m8_nut_af": params.M8_NUT_AF,
        "m8_nut_ac": params.M8_NUT_AC,
        "m8_nut_h": params.M8_NUT_H,
    }
    cfg.update(overrides)

    width = cfg["width"]             # 34.0 mm
    half_w = 0.5 * width             # 17.0 mm
    bite = cfg["throat_bite"]        # 52.0 mm (X_print = -52.0)
    r_c = 5.0
    x_spine_in = r_c + 0.5           # 5.5 mm so R=5 throat arc clears (0, 0) sharp table corner
    x_spine_out = x_spine_in + cfg["spine_t"]  # 23.5 mm

    y_top_jaw_in = 0.2                                   # leaves 0.2 mm proud pad grip on Z = 0 tabletop
    y_top_deck = cfg["pad_recess"] + cfg["top_jaw_t"]    # +17.0 mm (matches riser base Z)
    y_bot_jaw_in = -cfg["jaw_opening"]                   # -68.0 mm
    y_bot_jaw_out = y_bot_jaw_in - cfg["bot_jaw_t"]      # -86.0 mm

    # 1. Extrude main C-frame silhouette in XY (Z_print = 0 .. 34.0 mm) with R=5 mm throat corner arcs
    clamp = (
        cq.Workplane("XY")
        .moveTo(-bite, y_top_jaw_in)
        .lineTo(x_spine_in - r_c, y_top_jaw_in)
        .radiusArc((x_spine_in, y_top_jaw_in - r_c), r_c)
        .lineTo(x_spine_in, y_bot_jaw_in + r_c)
        .radiusArc((x_spine_in - r_c, y_bot_jaw_in), r_c)
        .lineTo(-bite, y_bot_jaw_in)
        .lineTo(-bite, y_bot_jaw_in - 12.0)
        .lineTo(-bite + 8.0, y_bot_jaw_out)
        .lineTo(x_spine_out - 4.0, y_bot_jaw_out)
        .lineTo(x_spine_out, y_bot_jaw_out + 4.0)
        .lineTo(x_spine_out, y_top_deck - 4.0)
        .lineTo(x_spine_out - 4.0, y_top_deck)
        .lineTo(-bite + 4.0, y_top_deck)
        .lineTo(-bite, y_top_deck - 4.0)
        .close()
        .extrude(width)
    )

    # 2. Cut 2.0 mm top-jaw pad pocket (45-deg roof at +Z_print end; flat floor [3.5, 30.2] clears 25.4 mm pad)
    pad_x_min = -bite + 4.0          # -48.0 mm
    pad_x_max = -6.0                 # -6.0 mm (42 mm long grip surface)
    pad_z_min = 3.5
    pad_z_max = width - 1.8          # 32.2 mm -> flat roof start at 30.2 mm (> 29.7 mm pad edge!)
    pad_d = cfg["pad_recess"]
    pad_yz = [
        (y_top_jaw_in - 0.2, pad_z_min),
        (y_top_jaw_in + pad_d, pad_z_min),
        (y_top_jaw_in + pad_d, pad_z_max - pad_d),
        (y_top_jaw_in - 0.2, pad_z_max),
    ]
    pad_cut = (
        cq.Workplane("YZ")
        .workplane(offset=pad_x_min)
        .polyline(pad_yz)
        .close()
        .extrude(pad_x_max - pad_x_min)
    )
    clamp = clamp.cut(pad_cut)

    # 3. Cut 45-deg vertical alignment keyway & 3x M4 heat-set inserts on 3230 mm^2 front spine face
    # Front vertical flat spans Y_print in [y_bot_jaw_out + 4.0, y_top_deck - 4.0] = [-82.0, +13.0].
    key_d = cfg["key_depth"]
    outer_hw = 0.5 * cfg["key_outer_w"]
    inner_hw = 0.5 * cfg["key_inner_w"]
    groove_xz = [
        (x_spine_out + 0.2, half_w - outer_hw),
        (x_spine_out - key_d, half_w - inner_hw),
        (x_spine_out - key_d, half_w + inner_hw),
        (x_spine_out + 0.2, half_w + outer_hw),
    ]
    p_groove = cq.Plane(
        origin=(0.0, y_bot_jaw_out - 2.0, 0.0),
        xDir=(1.0, 0.0, 0.0),
        normal=(0.0, -1.0, 0.0),
    )
    groove_cut = cq.Workplane(p_groove).polyline(groove_xz).close().extrude(-(y_top_deck - y_bot_jaw_out + 4.0))
    clamp = clamp.cut(groove_cut)

    # 3 x M4 brass heat-set insert pockets (teardrop roof pointing +Z_print) at groove floor
    r_m4 = 0.5 * cfg["m4_insert_d"]
    td_m4_yz: list[tuple[float, float]] = []
    for i in range(25):
        ang = math.radians(135.0) + math.radians(270.0) * (i / 24)
        td_m4_yz.append((r_m4 * math.cos(ang), r_m4 * math.sin(ang)))
    td_m4_yz.append((0.0, r_m4 * math.sqrt(2.0)))

    for z_ins in cfg["spine_insert_zs"]:
        poly = [(z_ins + py, half_w + pz) for py, pz in td_m4_yz]
        ins_cut = (
            cq.Workplane("YZ")
            .workplane(offset=x_spine_out - key_d + 0.2)
            .polyline(poly)
            .close()
            .extrude(-(cfg["m4_insert_depth"] + 0.2))
        )
        clamp = clamp.cut(ins_cut)

    # 4. Cut vertical M8 screw clearance bore through lower jaw (X_print = -28.0, Z_print = 17.0)
    sx = cfg["screw_y"]  # -28.0 mm
    td_m8 = _teardrop_xz(0.5 * cfg["m8_clear_d"])
    xz_bot = cq.Plane(origin=(0.0, y_bot_jaw_out - 0.2, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, 1.0, 0.0))
    m8_poly = [(sx + px, -(half_w + pz)) for px, pz in td_m8]
    m8_thru = (
        cq.Workplane(xz_bot)
        .polyline(m8_poly)
        .close()
        .extrude(cfg["bot_jaw_t"] + 0.5)
    )
    clamp = clamp.cut(m8_thru)

    # 5. Cut open-top (+Z_print) captive M8 hex-nut slot inside lower jaw (Y_print in [-80.5, -73.7])
    # Opening straight upward to Z_print = width avoids any internal bridge/overhang while
    # locking the nut against rotation on 4 hex facets and seating it over 5.5 mm of solid floor!
    nut_h = cfg["m8_nut_h"] + 0.4    # 6.9 mm vertical slot
    nut_y_min = y_bot_jaw_out + 5.5  # -80.5 mm (5.5 mm solid floor below nut!)
    nut_y_max = nut_y_min + nut_h    # -73.6 mm (5.6 mm solid roof above nut!)
    nut_af = cfg["m8_nut_af"] + 0.4  # 13.4 mm across flats
    nut_ac = nut_af / math.cos(math.radians(30.0))  # 15.47 mm across corners
    half_af = 0.5 * nut_af
    half_ac = 0.5 * nut_ac
    side_flat_z = half_af * math.tan(math.radians(30.0))  # ~3.87 mm

    # Hex-bottom channel in (X_print, Z_print) extruded from nut_y_min to nut_y_max:
    # Base vertex at Z_print = half_w - half_ac (9.26 mm), flats at sx +/- half_af, rising straight to width!
    nut_slot_xz = [
        (sx, half_w - half_ac),
        (sx + half_af, half_w - side_flat_z),
        (sx + half_af, width + 0.5),
        (sx - half_af, width + 0.5),
        (sx - half_af, half_w - side_flat_z),
    ]
    nut_plane = cq.Plane(origin=(0.0, nut_y_min, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
    nut_cut = (
        cq.Workplane(nut_plane)
        .polyline([(px, pz) for px, pz in nut_slot_xz])
        .close()
        .extrude(-nut_h)  # extrudes in +Y_print from nut_y_min to nut_y_max
    )
    clamp = clamp.cut(nut_cut)

    return clamp


def make_clamp_knob(**overrides) -> cq.Workplane:
    """Build a 6-lobe clamping knob with captive M8 hex-head pocket (sits flat on Z = 0)."""
    cfg = {
        "outer_d": params.CLAMP_KNOB_D,
        "height": params.CLAMP_KNOB_H,
        "m8_clear_d": params.M8_CLEAR_D,
        "m8_head_af": params.M8_HEAD_AF + 0.35,  # 13.35 mm snug hex socket
        "m8_head_h": params.M8_HEAD_H + 0.5,    # 6.0 mm pocket depth
        "lobe_count": 6,
    }
    cfg.update(overrides)

    r_out = 0.5 * cfg["outer_d"]
    h = cfg["height"]
    knob = cq.Workplane("XY").circle(r_out).extrude(h)

    # Cut 6 deep ergonomic finger scallops around perimeter
    n_lobes = int(cfg["lobe_count"])
    scallop_r = 6.5
    scallop_cr = r_out + 2.6
    pts = [
        (scallop_cr * math.cos(2.0 * math.pi * i / n_lobes), scallop_cr * math.sin(2.0 * math.pi * i / n_lobes))
        for i in range(n_lobes)
    ]
    scallops = cq.Workplane("XY").pushPoints(pts).circle(scallop_r).extrude(h + 0.5)
    knob = knob.cut(scallops)

    # Central M8 shaft bore (top face Z = h faces up toward clamp nut) + bottom hex-head pocket (Z = 0..head_h)
    thru = cq.Workplane("XY").circle(0.5 * cfg["m8_clear_d"]).extrude(h + 0.5)
    hex_ac = cfg["m8_head_af"] / math.cos(math.radians(30.0))
    hex_pocket = cq.Workplane("XY").polygon(6, hex_ac).extrude(cfg["m8_head_h"])

    return knob.cut(thru).cut(hex_pocket)


def make_clamp_swivel_pad(**overrides) -> cq.Workplane:
    """Build a Ø 32 mm 360-deg swivelling pressure foot capturing a regular M8 hex nut (flat on Z = 0).

    Uses a +Y side-entry circular T-slot with a 45-deg support-free retention roof and a
    45-deg teardrop cross-hole for a 2.5 mm zip tie (or 1.75 mm filament / M3 pin) keeper.
    """
    cfg = {
        "pad_d": params.CLAMP_SWIVEL_PAD_D,
        "height": params.CLAMP_SWIVEL_PAD_H,
        "boss_d": params.CLAMP_SWIVEL_BOSS_D,
        "base_h": params.CLAMP_SWIVEL_BASE_H,
        "floor_h": params.CLAMP_SWIVEL_FLOOR_H,
        "nut_pocket_d": params.CLAMP_SWIVEL_NUT_POCKET_D,
        "nut_pocket_h": params.CLAMP_SWIVEL_NUT_POCKET_H,
        "neck_d": params.CLAMP_SWIVEL_NECK_D,
        "keeper_d": params.CLAMP_SWIVEL_KEEPER_D,
        "keeper_y": params.CLAMP_SWIVEL_KEEPER_Y,
        "keeper_z": params.CLAMP_SWIVEL_KEEPER_Z,
    }
    cfg.update(overrides)

    r_pad = 0.5 * cfg["pad_d"]
    r_boss = 0.5 * cfg["boss_d"]
    base_h = cfg["base_h"]
    h = cfg["height"]

    r_nut = 0.5 * cfg["nut_pocket_d"]
    r_neck = 0.5 * cfg["neck_d"]
    z_floor = cfg["floor_h"]
    z_nut_top = z_floor + cfg["nut_pocket_h"]
    z_bevel_top = z_nut_top + (r_nut - r_neck)

    # 1. Revolved outer body sitting flat on Z = 0
    revolve_pts = [
        (0.0, 0.0),
        (r_pad, 0.0),
        (r_pad, base_h),
        (r_boss, h),
        (0.0, h),
    ]
    pad = cq.Workplane("XZ").polyline(revolve_pts).close().revolve(360.0, (0, 0, 0), (0, 1, 0))

    # 2. Cut axisymmetric center regular-M8-nut chamber + 45-deg conical retention roof + shaft neck
    center_cut_pts = [
        (0.0, z_floor),
        (r_nut, z_floor),
        (r_nut, z_nut_top),
        (r_neck, z_bevel_top),
        (r_neck, h + 0.5),
        (0.0, h + 0.5),
    ]
    center_cut = (
        cq.Workplane("XZ").polyline(center_cut_pts).close().revolve(360.0, (0, 0, 0), (0, 1, 0))
    )

    # 3. Cut matching +Y side-entry T-channel with 45-deg bevel roof
    slot_plane = cq.Plane(origin=(0.0, 0.0, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, 1.0, 0.0))
    slot_xz_pts = [
        (-r_nut, z_floor),
        (r_nut, z_floor),
        (r_nut, z_nut_top),
        (r_neck, z_bevel_top),
        (r_neck, h + 0.5),
        (-r_neck, h + 0.5),
        (-r_neck, z_bevel_top),
        (-r_nut, z_nut_top),
    ]
    slot_cut = cq.Workplane(slot_plane).polyline(slot_xz_pts).close().extrude(r_pad + 2.0)
    pad = pad.cut(center_cut).cut(slot_cut)

    # 4. Cut 45-deg teardrop cross-hole along X across +Y slot mouth for zip-tie / filament / M3 keeper
    rk = 0.5 * cfg["keeper_d"]
    yk = cfg["keeper_y"]
    zk = cfg["keeper_z"]
    td_yz: list[tuple[float, float]] = []
    for i in range(25):
        ang = math.radians(135.0) + math.radians(270.0) * (i / 24)
        td_yz.append((yk + rk * math.cos(ang), zk + rk * math.sin(ang)))
    td_yz.append((yk, zk + rk * math.sqrt(2.0)))
    keeper_cut = (
        cq.Workplane("YZ")
        .workplane(offset=-r_pad)
        .polyline(td_yz)
        .close()
        .extrude(2.0 * r_pad)
    )
    pad = pad.cut(keeper_cut)

    # 5. Shallow 0.4 mm centering groove on Z = 0 face for a Ø 28 mm stick-on grip pad
    ring_groove = (
        cq.Workplane("XY")
        .circle(r_pad - 1.2)
        .circle(r_pad - 2.2)
        .extrude(0.4)
    )
    return pad.cut(ring_groove)


def make_clamp_pad(**overrides) -> cq.Workplane:
    """Build a 2.2 mm textured TPU top-jaw grip pad (print 2x in TPU, or use as rubber template)."""
    cfg = {
        "length": 41.4,
        "width": 25.4,
        "thick": 2.2,
    }
    cfg.update(overrides)

    pad = cq.Workplane("XY").rect(cfg["length"], cfg["width"]).extrude(cfg["thick"])
    # Subtle 0.4 mm grip grooves on top face
    for gx in (-12.0, -4.0, 4.0, 12.0):
        groove = (
            cq.Workplane("XY")
            .workplane(offset=cfg["thick"] - 0.4)
            .center(gx, 0.0)
            .rect(2.0, cfg["width"] - 4.0)
            .extrude(0.5)
        )
        pad = pad.cut(groove)
    return pad


if __name__ == "__main__":
    c = make_table_clamp()
    bb = c.val().BoundingBox()
    print(f"table_clamp valid={c.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(c)
    except ImportError:
        pass
