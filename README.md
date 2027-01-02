# Swing Optix Camera Mounts (Wall Slider Rail + Table Clamp)

Parametric **CadQuery** 3D-printable mounts for a pair of **Uneekor Swing Optix** high-speed golf swing cameras in a simulator bay, generating `.step`, `.stl`, and `.3mf` files for a **Bambu Lab H2D** (PLA / PETG).

| Camera | Mount | Travel & Range | Reference |
| --- | --- | --- | --- |
| **Side / face-on** (2.5 mm fisheye, ~165° FOV), 5 ft from ball | **Wall-mounted slider rail** on 3/4" OSB at ~3.6 ft (1.10 m) hip height | **254.5 mm** (`54` teeth, ~10 in) single-piece rail; ~170 mm locked travel (`±18` teeth) | [Setup Guide (PDF)](https://download.uneekor.com/docs/Swing_Optix_Setup_Guide.pdf) |
| **Rear / down-the-line (DTL)** (3.1–8.6 mm telephoto zoom), 6 ft behind ball | **Dual-clamp table slider** with reversible `270 mm` adjustable slotted risers | **292.2 mm** (`62` teeth, ~11.5 in) single-piece rail; ~207 mm locked travel (`±22` teeth); **10–55 mm** table thickness (`1/2"`–`2"`+); **-245 to +185 mm** height range | [Setup Guide (PDF)](https://download.uneekor.com/docs/Swing_Optix_Setup_Guide.pdf) |

Each camera bolts directly via Uneekor's factory `1/4"-20` bracket into a rigid, zero-play **printed camera cradle** (with Uneekor's required **90° left portrait roll** baked in) on a separate-axis **±15° pan/tilt stage**. Both mounts share the same manual **module-1.5 / 20° rack-and-pinion slider** with an adjustable 45° gib and a **direct `M4 × 80 mm` thumb-cap slide lock**.

---

## Quick Start (Viewing, Testing & Exporting)

All CAD files are generated programmatically from Python (`CadQuery 2.8.0`) inside `.venv` (Python 3.12).

### 1. Live 3D Preview (Antigravity + OCP CAD Viewer)
Open the **OCP CAD Viewer** panel in Antigravity (configured via [`.vscode/settings.json`](.vscode/settings.json) to use `.venv`), then run:

```bash
.venv/bin/python assembly.py both    # both side wall + rear table mounts
.venv/bin/python assembly.py wall    # side wall mount only
.venv/bin/python assembly.py table   # rear table clamp mount only
```

You can also run any module in `parts/` directly (e.g., `.venv/bin/python parts/rail.py`) to inspect that single part in its print orientation.

### 2. Run Automated Geometry, Collision & FOV Tests
Verifies single-solid B-rep validity, `Z = 0` bed alignment, Bambu Lab H2D dual-nozzle fit (`≤ 300 × 320 mm`), zero 3D interference across full travel and `±15°` pan/tilt extremes (on both 2" and 1/2" tabletops), `≥ 50 mm` rear Micro-USB 3.0 clearance, `165°` fisheye FOV clearance, and telephoto zoom-ring finger access:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

### 3. Export `.step`, `.stl`, `.3mf` & Packed Bambu Studio H2D Plates
Generates all 15 single-part `.step` / `.stl` / `.3mf` files (`45` deliverables) **plus** ready-to-slice multi-object Bambu Studio build plates (`300 × 320 mm` H2D dual-nozzle area) in `out/plates/` (by mount) and `out/plates_by_color/` (7 color-grouped plates matching the assembly viewer colors, both as 7 individual `.3mf` files and 1 combined 7-plate project file `h2d_all_colors_multiplate.3mf`):

```bash
.venv/bin/python export.py          # exports individual parts + out/plates/*.3mf + out/plates_by_color/*.3mf
.venv/bin/python pack_plates.py     # regenerates out/plates/*.3mf + out/plates_by_color/*.3mf only
```

Ready-to-load build plates (`out/plates/`):
- **`h2d_side_mount_plate.3mf`** — Complete Side Wall Mount (`9` parts on 1 plate)
- **`h2d_rear_mount_plate.3mf`** — Complete Rear Table Mount (`17` rigid parts on 1 plate)
- **`h2d_max_pack_plate1.3mf`** & **`h2d_max_pack_plate2.3mf`** — All `26` rigid parts for both mounts packed onto `2` H2D plates (`83.8%` + `18.4%` bed fill)
- **`h2d_test_coupon_plate.3mf`** (`2` parts) & **`h2d_tpu_pads_plate.3mf`** (`2` TPU pads)

*(Open any plate in Bambu Studio via drag-and-drop / "Import geometry only" with Bambu Lab H2D selected — every part loads as a separate named, movable object.)*

*(If setting up `.venv` on a new machine: `uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python cadquery ocp_vscode`.)*

---

## Printable Parts & Print Settings

Every part is modelled flat on `Z = 0` in its **support-free** print orientation for a **Bambu Lab H2D** (`0.4 mm` nozzle, `≥ 4` wall loops, `25–35%` gyroid/grid infill):

| Part (`out/3mf/<part>.3mf`) | Side Qty | Rear Qty | Print Size `X × Y × Z` (mm) | Recommended Material | Notes |
| --- | :-: | :-: | --- | --- | --- |
| `rail_wall` | 1 | — | `254.47 × 62.00 × 16.00` | PLA | 54-tooth rack + 4× `#8` OSB counterbores + scale marks |
| `rail_table` | — | 1 | `292.17 × 62.00 × 16.00` | PLA | 62-tooth rack (fits `< 300 mm` H2D dual-nozzle bed) |
| `carriage` | 1 | 1 | `63.10 × 82.00 × 76.00` | PLA | Captive 45° dovetail saddle + USB strain-relief loop |
| `gib` | 1 | 1 | `74.00 × 7.00 × 10.60` | PLA | 45° preload bar with 3× M3 screw dimples |
| `pinion_knob` | 1 | 1 | `35.00 × 35.00 × 29.50` | PLA | 18-tooth drop-in pinion (`84.8 mm/turn`) + fluted knob |
| `lock_thumb_cap` | 1 | 1 | `19.81 × 20.00 × 12.00` | PLA | Press-fit `M4 × 80 mm` SHCS slide-lock cap (`1` per carriage) |
| `end_stop` | 2 | 2 | `16.00 × 62.00 × 9.00` | PLA | Symmetric cap (fits both rail ends) + cable tie slot |
| `pan_tilt` | 1 | 1 | `38.00 × 47.00 × 38.50` | PLA | Gusseted `±15°` 2-axis L-knuckle (`10 mm` cheek for `M4 × 8 mm` inserts) |
| `camera_cradle` | 1 | 1 | `55.20 × 37.00 × 14.70` | PLA | Direct `1/4"-20` 90°-roll portrait cradle |
| `table_clamp` | — | 2 | `75.50 × 103.00 × 34.00` | PLA or PETG | `10–55 mm` jaw range (`52 mm` bite); PETG resists creep |
| `clamp_knob` | — | 2 | `42.56 × 44.00 × 16.00` | PLA or PETG | Captive M8 hex-head clamping knob |
| `clamp_swivel_pad` | — | 2 | `32.00 × 32.00 × 13.00` | PLA or PETG | Captive regular-M8-nut 360° T-slot swivel foot (45° support-free) |
| `clamp_pad` | — | 2 | `41.40 × 25.40 × 2.20` | TPU *(or rubber sheet)* | Non-slip top-jaw pad (plus stick-on pad for swivel foot) |
| `riser` | — | 2 | `270.00 × 30.80 × 28.00` | PLA | Reversible slotted bar (`-245..-69 mm` drop-down / `-8..+185 mm` flip-up) |
| `test_fit_coupon` | *(test)* | *(test)* | `37.70 × 62.00 × 16.00` | PLA | **Print first** (~20 min) to verify M3/M4 inserts & sliding fit |

> [!TIP]
> **Print `test_fit_coupon.3mf` + `gib.3mf` first** before committing filament to `rail_wall` or `rail_table`. If dovetail play or insert fit needs tuning, adjust `CLEAR_SLIDE`, `M3_INSERT_D`, or `M4_INSERT_D` in [`params.py`](params.py) and re-run `export.py`.
>
> **Heat warning for PLA:** PLA softens around 55–60 °C. If your simulator bay is an unconditioned garage in summer or sits in direct sun / projector exhaust, print the load-bearing parts (`table_clamp`, `riser`, `carriage`) in **PETG**.

---

## Hardware Bill of Materials (Non-Printed)

### Per Slider & Camera Head *(Shared — multiply by 2 if building both mounts)*

| Qty | Hardware | Used For |
| :-: | --- | --- |
| 8 | **M3** brass heat-set inserts (`Kadrick M3 × 5 mm`, `Ø 4.5 mm` OD; `Ø 4.0 × 5.5 mm` pocket) | `4` in rail ends (`end_stop`), `3` in `carriage` gib jaw, `1` in `carriage` pinion retainer |
| 8 | `M3 × 10 mm` SHCS | `4` for `end_stop` (2/side; use washer or `M3 × 8` on blind rail ends), `3` for `gib` preload, `1` for pinion retainer (`~7.2 mm` reach past flipped Teks washer, filling the `5 mm` insert) |
| 1 | **Teks 5/8" Bonded Sealing Washer** (`#9/#10`, `OD 15.9 mm`, steel + EPDM) | Installed **flipped** (smooth steel side inward toward `pinion_knob` rim, EPDM rubber outward under `M3 × 10 mm` head) to retain `pinion_knob` |
| 5 | **M4** brass heat-set inserts (`Kadrick M4 × 8 mm`, `Ø 5.5 mm` OD; `Ø 5.1 × 8.5 mm` pocket) | `1` in `carriage` top slide-lock bridge, `2` in `carriage` pan shelf, `2` in `pan_tilt` `-X` cheek |
| 1 | `M4 × 80 mm` **fully-threaded** SHCS *(or longer; threads `≥ 65 mm`)* | Direct carriage slide lock: pressed **shank-first** into `lock_thumb_cap` (`~71.5 mm` exposed shank spans `58 mm` drop down to `-20 mm` carriage pocket floor — no 3-tooth pawl or M4 nut needed) |
| 4 | `M4 × 12 mm` SHCS + `4 × M4` washers | `pan_tilt` & `camera_cradle` pivots and `±15°` arc locks |
| 1 | `1/4"-20 UNC × 3/8"` bolt *(or camera D-ring thumbscrew)* | Bolts `camera_cradle` directly into Uneekor's factory camera bracket |

### Side Wall Mount Additions (`rail_wall` → 3/4" OSB)

| Qty | Hardware | Used For |
| :-: | --- | --- |
| 4 | `#8 × 1"` (or `3/4"`) pan- or washer-head wood screws | Screwed straight into 3/4" OSB (avoid cone countersunk heads; keep `≥ 10 mm` from OSB edges) |

### Rear Table Mount Additions (`table_clamp` ×2 + `riser` ×2 → `rail_table`)

| Qty | Hardware | Used For |
| :-: | --- | --- |
| 2 | `M8 × 90 mm` hex-head bolts | `table_clamp` clamping screws |
| 6 | `M8` regular hex nuts *(DIN 934 / ISO 4032, 13 mm AF)* | `2` captured in lower clamp jaws + `2` glued flush onto bolt tips inside `clamp_swivel_pad` + `2` optional bottom lock nuts *(`4` total if omitting bottom lock nuts — no thin jam nut needed)* |
| 10 | **M4** brass heat-set inserts (`Kadrick M4 × 8 mm`, `Ø 5.5 mm` OD; `Ø 5.1 × 8.5 mm` pocket) | `6` in `table_clamp` front spine grooves (`3 × 2`), `4` in `riser` rail heads (`2 × 2`) |
| 4 | `M4 × 25 mm` SHCS + `4 ×` **Teks 5/8" Bonded Sealing Washers** | Clamps both `riser` slots onto `table_clamp` front spine faces (EPDM rubber against `riser` bar, no `lock_thumb_cap`; `~6.2 mm` M4 insert engagement, `8.2 mm` clear behind `rail_table`) |
| 4 | `M4 × 10 mm` **low-head SHCS** *(DIN 7984, head height `≤ 2.8 mm`)* | Fastens `rail_table` onto `riser` heads (sits recessed below pinion/pawl sweep) |

---

## Assembly & Calibration Notes

> [!TIP]
> **Looking for the full illustrated step-by-step build manual?** See **[`ASSEMBLY.md`](ASSEMBLY.md)** for a complete Table of Contents, Parts & Hardware Checklists, Heat-Set Insert map, Mermaid workflows, and labeled CAD diagrams.

1. **Verify `# UNVERIFIED` dimensions with calipers first:** Check your Uneekor `1/4"-20` bracket thickness and thread depth (`CAM_BRACKET_T`, `CAM_CRADLE_MOUNT_WALL` in [`params.py`](params.py)) so the `1/4"-20` bolt engages ~4–5 mm of thread without bottoming out against the aluminum camera housing.
2. **Install heat-set inserts square** using a soldering iron before assembling the carriage, clamps, and risers.
3. **Assemble each slider:**
   - Slide `gib` into the lower `carriage` jaw, engage the 3 × M3 preload screws into the gib dimples, and slide `carriage` onto the rail. Adjust the 3 M3 screws evenly until sliding play is zero without binding.
   - Press the `M4 × 80 mm` **fully-threaded** SHCS (or longer, threads `≥ 65 mm`) **shank-first** through `lock_thumb_cap` (`~71.5 mm` exposed shank) and thread it down through the carriage's top M4 insert (`58 mm` drop down to the `-20 mm` lower pocket floor, leaving `~13.5 mm` clearance under the red cap — no 3-tooth pawl or glued M4 nut needed).
   - Drop `pinion_knob` into the front bore and retain with `1 × M3 × 10 mm` SHCS + `1 ×` **flipped Teks 5/8" Bonded Sealing Washer** (smooth galvanized steel face inward against the carriage boss / `Ø 35 mm` pinion rim, EPDM rubber outward under the M3 head; nudge the washer slightly upward on the M3 shank while tightening so it clears the `Ø 28 mm` fluted grip). Screw an `end_stop` onto each end of the rail.
4. **Orient & wire the cameras:**
   - Bolt each camera into `camera_cradle` so it sits **rolled 90° to the left** (portrait orientation per the Uneekor guide). Keep the cradle's anti-twist rails behind the front lens plane so the `165°` fisheye FOV stays clear.
   - Leave the right-angle Micro-USB 3.0 plug and blue/red status LED unobstructed (`≥ 50 mm` rear clearance is built in), and zip-tie the USB cable to the strain-relief slots on `camera_cradle`, `carriage`, and `end_stop` so cable weight never pulls on the Micro-B port. *(Note: Uneekor's 15 ft and 21 ft repeater cables cannot be extended.)*
5. **Assemble & adjust the rear table clamps (`2×`):**
   - Press each `M8 × 90 mm` hex bolt head into `clamp_knob`, optionally thread a regular `M8` hex nut down near the knob as a bottom vibration lock nut *(no thin jam nut needed)*, slide a regular `M8` hex nut into the lower-jaw side slot, thread the bolt up into the throat, thread a regular `M8` hex nut **flush** onto the top bolt tip with a tiny drop of superglue/threadlocker on the tip threads *(keep glue off the outer hex flats)*, slide `clamp_swivel_pad`'s side T-slot over the nut, loop a `2.5 mm` nylon zip tie *(or `1.75 mm` filament pin)* through the cross-hole keeper and snip flush, and seat `clamp_pad` into the top-jaw recess.
   - Bolt `rail_table` onto the stepped heads of both `riser` bars using the `4 × M4 × 10 mm` button-head screws (`X = ±114.08 mm`, `Z = ±7.0 mm`).
   - Attach both `riser` bars into the `45°` front spine keyways on `table_clamp` using `4 × M4 × 25 mm` SHCS + `4 ×` **Teks 5/8" Bonded Sealing Washers** (EPDM rubber side flat against the `riser` bar face, steel backing under the M4 head — no `lock_thumb_cap` needed):
     - **Tall table (`> 3.6 ft`):** Mount `riser` pointing **down** (`-245 mm` to `-69 mm` below tabletop; default `-140 mm`) using spine inserts `(-72, -38 mm)` or `(-38, +2 mm)`.
     - **Shorter table:** Flip the exact same `riser` **180° pointing up** (`-8 mm` to `+185 mm` above tabletop) using spine inserts `(-72, -38 mm)` or `(-38, +2 mm)`. Use the embossed `10 mm` scale marks to set both sides level, and tighten the optional bottom regular `M8` lock nuts against the clamps once positioned.

---

## Repository Layout

```
README.md            # Project overview, BOM, printing & quick start (this file)
ASSEMBLY.md          # Illustrated step-by-step assembly manual (`docs/images/*.png` + Mermaid)
AGENTS.md            # AI agent instructions, CAD design rules, and conventions
params.py            # All shared dimensions, tolerances, and hardware sizes (mm)
parts/               # One CadQuery module per printable part (`make_<part>() -> cq.Workplane`)
  gears.py           # Pure-CadQuery ISO 53 20° involute rack & spur gear builder
  rail.py            # Parameterized dovetail rack rail (`rail_wall` 54T, `rail_table` 62T)
  carriage.py        # Captive dovetail saddle, pinion bore, pawl pocket, pan shelf
  pinion_knob.py     # 18-tooth drop-in spur pinion + fluted hand knob
  rack_lock.py       # Press-fit M4 slide-lock thumbscrew cap (`make_lock_thumb_cap`; legacy `make_rack_lock` unused)
  gib.py             # 45° tapered preload gib strip
  end_stop.py        # Symmetric dual-M3 rail end stop
  pan_tilt.py        # ±15° 2-axis pan/tilt L-knuckle
  camera_cradle.py   # Direct 1/4"-20 90°-roll portrait camera cradle
  table_clamp.py     # 10–55 mm C-clamp, M8 knob, captive-M8-nut swivel pad, grip pad
  riser.py           # Reversible 270 mm front-mounted slotted height riser (`-245..+185 mm`)
  test_fit_coupon.py # 8-tooth tolerance & heat-set insert test coupon
assembly.py          # Mounted wall & table `cq.Assembly` previews (`wall`, `table`, `both`)
export.py            # Validates and exports all STEP / STL / 3MF files + H2D plates into `out/`
pack_plates.py       # 2D MaxRects packer & multi-object 3MF generator (`out/plates/` & `out/plates_by_color/`)
render_docs.py       # Generates labeled CAD technical diagrams for `ASSEMBLY.md` (`docs/images/`)
docs/images/         # Pre-rendered CAD assembly graphics embedded in `ASSEMBLY.md`
tests/               # Automated B-rep, bed-fit, collision, USB, FOV & 3MF plate packing tests
out/                 # Generated STEP / STL / 3MF binaries, `out/plates/` & `out/plates_by_color/` (exported by `export.py`)
```
