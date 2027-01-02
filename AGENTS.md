# AGENTS.md — AI Agent & CAD Engineering Rules

Technical rules, geometric constraints, and coding conventions for AI agents working in this repository. For user-facing hardware BOM, printing settings, and physical assembly instructions, see [README.md](README.md).

## 1. Project scope

Generate parametric **CadQuery** 3D-printable models (`.step`, `.stl`, `.3mf`) for two **Uneekor Swing Optix** high-speed golf swing camera mounts:

- **Side / face-on (2.5 mm fisheye):** one-piece `54`-tooth (`254.47 mm` / `10.02 in`) rack-and-pinion slider rail screwed directly into a **3/4 in (19 mm) OSB wall** at ~3.6 ft (`~1.10 m`) height.
- **Rear / down-the-line (3.1–8.6 mm telephoto zoom):** one-piece `62`-tooth (`292.17 mm` / `11.50 in`) rack-and-pinion slider rail bolted to two reversible `270 mm` front-mounted slotted risers (`-245..+185 mm` height range) on wide-range (`10–64 mm` jaw opening) screw C-clamps.

All geometry is generated **from code in `params.py` and `parts/`**. Never hand-edit files in `out/`; modify source parameters/builders and re-export via `export.py`.

## 2. Hard physical & engineering constraints

### Uneekor Swing Optix camera ([Setup Guide PDF](https://download.uneekor.com/docs/Swing_Optix_Setup_Guide.pdf))

- **Direct camera mounting:** Each camera attaches to its dedicated mount via Uneekor's factory **1/4"-20 female brass bracket** bolted straight into `parts/camera_cradle.py` (with anti-twist register walls around the `29 × 29 mm` camera cube).
- **Mandatory 90° left portrait roll:** Baked directly into `camera_cradle.py`, paired with a separate-axis **±15° pan / ±15° tilt** stage (`parts/pan_tilt.py`). Never use printed ball joints (PLA creeps and loses roll alignment).
- **Optical & ring clearances:**
  - Face-on `2.5 mm` fisheye (`~165°` diagonal FOV): keep all printed geometry behind the front camera/lens plane and clear of an **85° half-angle** FOV cone across all `±15°` pan/tilt angles.
  - DTL `3.1–8.6 mm` varifocal telephoto zoom (`~Ø 40 × 50 mm` + `~8 mm` radial thumbscrews): keep 360° finger room around focus, aperture, and zoom rings.
- **Rear connectors & cables:** Maintain **≥ 50 mm unobstructed clearance** behind the rear camera panel for the right-angle Micro-USB 3.0 plug + thumbscrew and 6-pin PWR connector, keep the status LED visible, and preserve strain-relief slots on `camera_cradle`, `carriage`, and `end_stop`.
- **Unverified envelopes in `params.py`:** Physical camera/bracket dimensions (`CAM_BODY_*`, `CAM_BRACKET_*`, `FISHEYE_*`, `TELEPHOTO_*`, `CAM_CRADLE_MOUNT_WALL`, `USB_REAR_CLEARANCE`) are marked `# UNVERIFIED`. Replace with `# measured YYYY-MM-DD` once verified with calipers.

### Mechanical & material constraints

- **Zero-vibration rigidity:** Global-shutter 120–180 fps capture exposes any wobble. Prioritize wide footprints, metal screws into **brass heat-set inserts** (M3/M4), preloaded 45° gib (`gib.py`), and positive mechanical locks.
- **PLA creep rule:** Parts are printed primarily in **PLA** on a **Bambu Lab H2D** (`300 × 320 × 320 mm` dual-nozzle / `325 × 320 × 325 mm` single-nozzle, `0.4 mm` nozzle). Never rely on printed spring arms, snap preload, or printed load-bearing threads — use metal screws + heat-set inserts or captured M8 nuts.
- **Wall & table fastener rules:**
  - OSB holes use flat-bottom counterbores (`Ø 4.8 mm` thru, `Ø 9.6 × 3.2 mm` cbore), never cone countersinks (which split printed layers).
  - `rail_table` (`dual_bolt_ends=True`) puts two M4 counterbored holes (`Z = +7.0` and `-7.0 mm`) at `X = ±114.08 mm`; screw heads must sit below `Y_rail = 6.0 mm` (use `M4 × 10 mm` button-head screws).
- **Rack-and-pinion constants (shared across both mounts):**
  - **Module `m = 1.5 mm`, `20°` pressure angle, `10 mm` face width** (`p = π·m ≈ 4.712 mm`, tooth depth `3.375 mm`), implemented analytically in `parts/gears.py`.
  - **Pinion:** `z = 18` teeth (`27.0 mm` pitch Ø, `30.0 mm` tip Ø, `84.8 mm/turn`).
  - **Lock:** Direct `M4 × 80 mm` fully-threaded SHCS with press-fit `lock_thumb_cap` (`parts/rack_lock.py: make_lock_thumb_cap`) threading through the carriage top M4 bridge (`58 mm` drop to `-20 mm` pocket floor; no 3-tooth pawl).
  - **Tooth count parity:** Always use **even** tooth counts (`54` wall, `62` table) so `slide_x = 0.0` (the center `0` scale mark) aligns with a rack tooth space for dead-center locking, and keep lengths `< 300 mm` for single-piece H2D dual-nozzle printing.

## 3. Environment & repository layout

- **OS & IDE:** macOS, Antigravity with the **OCP CAD Viewer** extension (`ocp_vscode==4.4.0`).
- **Python environment:** `.venv` (Python 3.12, `cadquery==2.8.0`, `ocp-vscode==4.4.0`, configured in `.vscode/settings.json`). Never use system `/usr/bin/python3` (3.9.6).

```
README.md              # User-facing overview, BOM, printing & assembly guide
AGENTS.md              # Agent rules, CAD constraints & conventions (this file)
params.py              # Single source of truth for dimensions, tolerances & hardware sizes (mm)
parts/                 # One module per printable part, exposing make_<part>(**overrides) -> cq.Workplane
  __init__.py
  gears.py             # Analytical ISO 53 20° involute rack & spur gear builders
  rail.py              # Parameterized 45° dovetail rack rail (`54T` wall / `62T` table)
  carriage.py          # Captive dovetail saddle, gib housing, pinion bore, pawl slot, pan shelf
  pinion_knob.py       # 1-piece 18T spur pinion + bearing journal + fluted knob
  rack_lock.py         # Press-fit M4 slide-lock thumbscrew cap (`make_lock_thumb_cap`; legacy `make_rack_lock` unused)
  gib.py               # 45° preload gib strip
  end_stop.py          # Symmetric dual-M3 rail end cap
  pan_tilt.py          # ±15° 2-axis pan/tilt L-knuckle (`make_curved_slot_solid` helper)
  camera_cradle.py     # Direct 1/4"-20 portrait cradle (90° left roll + anti-twist rails)
  table_clamp.py       # Wide-range C-clamp (front 3230 mm^2 45-deg keyway + 3x M4 inserts), M8 knob, swivel foot, pad
  riser.py             # Edge-printed reversible 270 mm slotted riser (`-245..+185 mm`)
  test_fit_coupon.py   # 8-tooth dovetail & M3/M4 heat-set insert calibration coupon
assembly.py            # `make_wall_assembly()`, `make_table_assembly()`, live `ocp_vscode` preview
export.py              # Validates & exports STEP / STL / 3MF + packed H2D plates into `out/`
pack_plates.py         # 2D MaxRects packer & multi-object / multi-plate 3MF generator (`out/plates/`, `out/plates_by_color/`)
render_docs.py         # Generates labeled CAD assembly diagrams for `ASSEMBLY.md` (`docs/images/*.png`)
ASSEMBLY.md            # Illustrated step-by-step assembly guide (`docs/images/` + Mermaid)
tests/
  test_wall_mount.py   # Phase 1 B-rep, H2D fit, collision, USB & 165° FOV cone tests
  test_table_mount.py  # Phase 2 B-rep, H2D fit, 2" & 1/2" tabletop collisions (-220..+170 mm), telephoto ring & USB tests
  test_plate_packing.py # Validates H2D multi-object & color-grouped multi-plate .3mf files (counts, Z=0, 300x320 bed fit, gaps)
out/                   # Generated `.step`, `.stl`, `.3mf`, `plates/*.3mf` & `plates_by_color/*.3mf` files (exported by `export.py`)
```

## 4. Coding & CAD conventions

- **Units:** Millimetres (`IN = 25.4`). Never hardcode magic dimensions in `parts/` — read from `params.py` or a named `cfg` override.
- **Print orientation:** Z-up, sitting flat on `Z = 0` (`bb.zmin == 0.0 ± 1e-3`) with `≤ 45°` overhangs (use 45° teardrops on horizontal holes and chamfers instead of bottom fillets). Keep `show(...)` calls under `if __name__ == "__main__":` so imports have zero side effects.
- **Rigid assembly transforms only:** Keep `assembly.py` placement transforms as pure rigid rotations (`det = +1`) + translations. Never apply `mirror()` inside `assembly.py` without verifying solid handedness.
- **Bed limits:** Every exported solid must be a single valid B-rep (`wp.val().isValid() and len(wp.solids().vals()) == 1`) fitting inside the Bambu Lab H2D dual-nozzle envelope (`300 × 320 × 320 mm`).

## 5. Verification & export workflow

Run both checks after any edit to `params.py`, `parts/*.py`, `assembly.py`, `export.py`, or `pack_plates.py`:

```bash
# 1. Automated B-rep, H2D bed-fit, multi-pose collision, USB-clearance, FOV & plate-packing tests
.venv/bin/python -m unittest discover -s tests -v

# 2. Validate and regenerate all 45 single-part deliverables + 7 packed & 8 color-grouped H2D .3mf files
.venv/bin/python export.py
```

When previewing changes live in the IDE's OCP CAD Viewer, run `.venv/bin/python assembly.py both` (or `wall` / `table`).
