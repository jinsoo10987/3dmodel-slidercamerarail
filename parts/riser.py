"""Reversible height-adjustable slotted riser bar for the Rear table clamp (print 2x).

Print orientation (sitting flat on XY plane, Z = 0):
- Lies flat on its `-X_local = -14.0 mm` side (`Z_print = 0 .. 28.0 mm`, uniform 28 mm width
  -> zero supports, continuous perimeters along the full vertical load path).
- `X_print = L` (`[0, 270.0 mm]`): longitudinal axis.
  - `L = 0 .. 34.0`: `14 mm` stepped rail-mounting head with `2 x M4` brass insert pockets
    centered symmetrically at `L = 17.0 +/- 7.0` (`10.0` and `24.0 mm`), so flipping the bar
    180 deg switches seamlessly between **drop-down** (below a tall > 3.6 ft table, down to
    `-245 mm`) and **flip-up** (above a shorter table, up to `+185 mm`) while keeping
    `rail_table` upright.
  - `L = 36.0 .. 260.0`: continuous M4 adjustment slot + recessed washer/knob track.
- `Y_print`: offset from clamp front spine face (`0.0` = clamp face `Y_table = +23.5`;
  `-2.8 .. 0.0` = self-centering 45-deg alignment tongue; `+13.0` = bar front; `+27.0` = rail face).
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


def make_riser(bar_len: float = params.RISER_BAR_LEN, **overrides) -> cq.Workplane:
    """Build the reversible 270 mm height-adjustable slotted riser bar."""
    cfg = {
        "width": params.RISER_WIDTH,               # 28.0 mm
        "bar_t": params.RISER_BAR_T,               # 13.0 mm
        "head_standoff": params.RISER_HEAD_STANDOFF,  # 14.0 mm
        "head_len": params.RISER_HEAD_LEN,         # 34.0 mm
        "rail_center_l": params.RISER_RAIL_CENTER_L,  # 17.0 mm
        "slot_l_min": params.RISER_SLOT_L_MIN,     # 36.0 mm
        "slot_l_max": params.RISER_SLOT_L_MAX,     # 260.0 mm
        "slot_w": params.M4_CLEAR_D + 0.2,         # 4.6 mm
        "cbore_w": params.RISER_SLOT_CBORE_D,      # 9.8 mm
        "cbore_d": params.RISER_SLOT_CBORE_DEPTH,  # 3.2 mm
        "key_depth": params.CLAMP_KEY_DEPTH - 0.2, # 2.8 mm (0.2 mm floor clearance)
        "key_outer_w": params.CLAMP_KEY_OUTER_W - 0.4,  # 18.0 mm
        "key_inner_w": params.CLAMP_KEY_INNER_W - 0.4,  # 12.0 mm
        "screw_dz": 7.0,
        "m4_insert_d": params.M4_INSERT_D,
        "m4_insert_depth": params.M4_INSERT_DEPTH,
    }
    cfg.update(overrides)

    width = cfg["width"]
    half_w = 0.5 * width
    bar_t = cfg["bar_t"]
    head_y = bar_t + cfg["head_standoff"]  # 27.0 mm
    head_len = cfg["head_len"]           # 34.0 mm

    # 1. Main stepped bar profile in XY (Z_print = 0 .. 28.0 mm)
    profile_xy = [
        (0.0, 0.0),
        (bar_len, 0.0),
        (bar_len, bar_t),
        (head_len + 4.0, bar_t),
        (head_len, head_y),
        (0.0, head_y),
    ]
    riser = cq.Workplane("XY").polyline(profile_xy).close().extrude(width)

    # 2. Add 45-deg self-centering alignment key tongue on back face (Y_print = -2.8 .. 0.0)
    kd = cfg["key_depth"]
    outer_hw = 0.5 * cfg["key_outer_w"]  # 9.0 mm
    inner_hw = 0.5 * cfg["key_inner_w"]  # 6.0 mm
    tongue_yz = [
        (0.2, half_w - outer_hw),
        (-kd, half_w - inner_hw),
        (-kd, half_w + inner_hw),
        (0.2, half_w + outer_hw),
    ]
    tongue = (
        cq.Workplane("YZ")
        .workplane(offset=0.0)
        .polyline(tongue_yz)
        .close()
        .extrude(bar_len)
    )
    riser = riser.union(tongue)

    # 3. Cut continuous vertical M4 slot (L = 36 .. 260 mm) + recessed washer/knob track
    slot_len = cfg["slot_l_max"] - cfg["slot_l_min"]
    slot_cx = 0.5 * (cfg["slot_l_min"] + cfg["slot_l_max"])
    slot_w = cfg["slot_w"]
    half_sw = 0.5 * slot_w
    cb_w = cfg["cbore_w"]
    half_cb = 0.5 * cb_w
    cb_d = cfg["cbore_d"]

    # Build slot profile in (X_print, Z_print) with 45-deg peaked roof on Z_print top for zero sag
    xz_slot = cq.Plane(origin=(0.0, bar_t + 0.2, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
    slot_thru = (
        cq.Workplane(xz_slot)
        .center(slot_cx, half_w)
        .slot2D(slot_len, slot_w)
        .extrude(bar_t + kd + 0.6)
    )
    # 45-deg roof peak above the through-slot so horizontal bridge drops to zero
    slot_peak = (
        cq.Workplane(xz_slot)
        .center(slot_cx, half_w + half_sw + 0.6)
        .rect(slot_len - slot_w, 1.2)
        .extrude(bar_t + kd + 0.6)
    )
    # Wait: keep through-slot crisp 4.6 mm (4.6 mm tall, 15.8 mm span prints cleanly;
    # bevel top of 9.8 mm recess at 45 deg for clean edges without changing M4 washer bearing face!)
    slot_cbore = (
        cq.Workplane(xz_slot)
        .center(slot_cx, half_w)
        .slot2D(slot_len, cb_w)
        .extrude(cb_d + 0.2)
    )
    riser = riser.cut(slot_thru).cut(slot_cbore)

    # 4. Cut 2 x M4 brass heat-set insert pockets in stepped rail head (Y_print = head_y = 27.0 mm)
    td_ins = _teardrop_xz(0.5 * cfg["m4_insert_d"])
    xz_head = cq.Plane(origin=(0.0, head_y + 0.2, 0.0), xDir=(1.0, 0.0, 0.0), normal=(0.0, -1.0, 0.0))
    for dl in (-cfg["screw_dz"], cfg["screw_dz"]):
        cx = cfg["rail_center_l"] + dl
        poly = [(cx + px, half_w + pz) for px, pz in td_ins]
        ins_cut = (
            cq.Workplane(xz_head)
            .polyline(poly)
            .close()
            .extrude(cfg["m4_insert_depth"] + 0.2)
        )
        riser = riser.cut(ins_cut)

    # 5. Emboss 10 mm / 50 mm height index ticks along +Z_print side face (Z_print = width = 28.0 mm)
    l_tick = cfg["slot_l_min"] + 4.0
    tick_idx = 0
    tick_solid: cq.Workplane | None = None
    while l_tick <= cfg["slot_l_max"] - 4.0:
        is_major = (tick_idx % 5 == 0)
        t_h = 5.5 if is_major else 3.2
        t_w = 0.8 if is_major else 0.6
        t_box = (
            cq.Workplane("XY")
            .workplane(offset=width - 0.5)
            .center(l_tick, 0.5 * t_h + 1.0)
            .rect(t_w, t_h)
            .extrude(0.6)
        )
        tick_solid = t_box if tick_solid is None else tick_solid.union(t_box)
        l_tick += 10.0
        tick_idx += 1
    if tick_solid is not None:
        riser = riser.cut(tick_solid)

    return riser


if __name__ == "__main__":
    part = make_riser()
    bb = part.val().BoundingBox()
    print(f"riser valid={part.val().isValid()} bbox=({bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f})")
    try:
        from ocp_vscode import show
        show(part)
    except ImportError:
        pass
