# Assembly Guideline — Uneekor Swing Optix Custom Slider Mounts

Step-by-step build, mounting, cabling, and calibration guide for both **Uneekor Swing Optix** high-speed camera mounts:
- **Side / Face-On Mount (`rail_wall`):** One-piece `254.5 mm` (`54`-tooth) rack-and-pinion slider screwed directly to a **3/4 in (19 mm) OSB wall** at ~3.6 ft (`1.10 m`) height.
- **Rear / Down-the-Line Mount (`rail_table`):** One-piece `292.2 mm` (`62`-tooth) rack-and-pinion slider bolted to dual **270 mm reversible slotted risers** on **10–55 mm** (`1/2"`–`2"`+) wide-range table C-clamps (`-245 mm` to `+185 mm` height adjustment).

![Complete System Overview of Both Swing Optix Mounts](docs/images/01_overview_both_mounts.png)

---

## Table of Contents

- [1. Before You Start (Checks & Print Verification)](#1-before-you-start-checks--print-verification)
- [2. Items Needed](#2-items-needed)
  - [2.1 Printed Parts Checklist (34 Total Parts)](#21-printed-parts-checklist-34-total-parts)
  - [2.2 Non-Printed Hardware BOM](#22-non-printed-hardware-bom)
  - [2.3 Tools & Consumables](#23-tools--consumables)
- [3. Phase 1 — Brass Heat-Set Insert Installation](#3-phase-1--brass-heat-set-insert-installation)
- [4. Phase 2 — Slider Carriage, Gib, Pinion & Pawl Lock *(Build 2×)*](#4-phase-2--slider-carriage-gib-pinion--pawl-lock-build-2x)
- [5. Phase 3 — 2-Axis Pan/Tilt Knuckle & Cradle Mechanics *(Build 2×)*](#5-phase-3--2-axis-pantilt-knuckle--cradle-mechanics-build-2x)
- [6. Phase 4 — Camera Mounting (`90°` Roll), Lenses & Cabling *(Build 2×)*](#6-phase-4--camera-mounting-90-roll-lenses--cabling-build-2x)
- [7. Phase 5 — Side (Face-On) OSB Wall Mount Installation](#7-phase-5--side-face-on-osb-wall-mount-installation)
- [8. Phase 6 — Rear (DTL) Table Clamp & Reversible Riser Installation](#8-phase-6--rear-dtl-table-clamp--reversible-riser-installation)
- [9. Final Alignment, Pawl Locking & Troubleshooting](#9-final-alignment-pawl-locking--troubleshooting)

---

## 1. Before You Start (Checks & Print Verification)

```mermaid
flowchart LR
    A["1. Print test_fit_coupon<br/>+ gib + rack_lock"] --> B["2. Check camera 1/4-20<br/>bracket thread depth"]
    B --> C["3. Install 16x M3<br/>+ 20x M4 inserts"]
    C --> D["4. Assemble 2x sliders<br/>+ pan/tilt cradles"]
    D --> E["5. Mount Swing Optix<br/>90 deg left + USB cable"]
    E --> F["6A. Screw rail_wall<br/>to 3/4 in OSB wall"]
    E --> G["6B. Clamp table_clamps<br/>+ risers + rail_table"]
    F --> H["7. Center at 0,<br/>aim & lock pawls"]
    G --> H
```

1. **Test-fit first (~20 min print):** Print [`out/plates/h2d_test_coupon_plate.3mf`](out/plates/h2d_test_coupon_plate.3mf) (`test_fit_coupon`, `gib`, `rack_lock`) before full rails/clamps. Confirm Kadrick **`M3 × 5 mm`** (`Ø 4.5 mm` OD in `Ø 4.0 × 5.5 mm` pocket) and **`M4 × 8 mm`** (`Ø 5.5 mm` OD in `Ø 5.1 × 8.5 mm` pocket) heat-set inserts melt in cleanly and that the dovetail/pawl slide smoothly without binding. If adjustments are needed, update `CLEAR_SLIDE`, `M3_INSERT_D`, or `M4_INSERT_D` in [`params.py`](params.py) and re-run `.venv/bin/python export.py`.
2. **Verify `# UNVERIFIED` camera bracket depth with calipers:** `camera_cradle` has a `5.5 mm` mounting wall (`CAM_CRADLE_MOUNT_WALL`). Measure Uneekor's factory `1/4"-20` brass bracket depth before tightening the `1/4"-20 × 3/8"` (`9.5 mm`) bolt so ~`4 mm` of thread engages cleanly without bottoming against the aluminum camera housing.
3. **Check bay temperature (PLA vs PETG):** PLA softens near `55–60 °C`. For warm/unconditioned garages or direct projector exhaust, print the load-bearing parts (`table_clamp`, `rack_lock`, `riser`, `carriage`) in **PETG**.

> [!CAUTION]
> **Never substitute cone/countersunk screws on printed parts.** Flat-head countersinks act like wedges and split 3D-printed layer lines. Use **socket-head cap screws (SHCS)** (and **pan/washer-head** wood screws for OSB) everywhere specified below.

---

## 2. Items Needed

### 2.1 Printed Parts Checklist (34 Total Parts)

All `32` rigid PLA/PETG parts + `2` TPU clamp pads are packed in [`out/plates_by_color/h2d_all_colors_multiplate.3mf`](out/plates_by_color/h2d_all_colors_multiplate.3mf) (matching the color plates below) as well as mount-grouped files in [`out/plates/`](out/plates/).

| Plate / Color | Printed Part | Side Qty | Rear Qty | Total | Purpose |
| --- | --- | :-: | :-: | :-: | --- |
| **1. Charcoal (PLA)** | `rail_wall` | 1 | — | **1** | `54T / 254.5 mm` OSB slider rail |
| **1. Charcoal (PLA)** | `rail_table` | — | 1 | **1** | `62T / 292.2 mm` table slider rail |
| **1. Charcoal (PLA)** | `table_clamp` | — | 2 | **2** | Wide-range `10–55 mm` C-clamp frame |
| **1. Charcoal (PLA)** | `clamp_swivel_pad` | — | 2 | **2** | Captive M8-nut `360°` T-slot swivel foot |
| **2. Blue (PLA/PETG)** | `carriage` | 1 | 1 | **2** | Captive dovetail saddle + pan shelf |
| **2. Blue (PLA/PETG)** | `riser` | — | 2 | **2** | Reversible `270 mm` height bar |
| **3. Orange (PLA)** | `pinion_knob` | 1 | 1 | **2** | 1-piece `18T` pinion + hand knob |
| **3. Orange (PLA)** | `end_stop` | 2 | 2 | **4** | Symmetric end caps + USB tie slot |
| **3. Orange (PLA)** | `clamp_knob` | — | 2 | **2** | Captive `M8` clamping knob |
| **4. Red (PLA/PETG)** | `rack_lock` | 1 | 1 | **2** | 3-tooth zero-backlash locking pawl |
| **4. Red (PLA)** | `lock_thumb_cap` | 1 | 5 | **6** | Press-fit `M4` SHCS thumb knobs |
| **5. Green (PLA)** | `pan_tilt` | 1 | 1 | **2** | `±15°` 2-axis L-knuckle stage |
| **5. Green (PLA)** | `camera_cradle` | 1 | 1 | **2** | Direct `1/4"-20` `90°`-roll cradle |
| **6. Yellow (PLA)** | `gib` | 1 | 1 | **2** | `45°` preload strip (`3×` dimples) |
| **7. TPU Black (TPU)** | `clamp_pad` | — | 2 | **2** | Non-slip top-jaw grip pad *(or rubber sheet)* |

---

### 2.2 Non-Printed Hardware BOM

| Fastener / Component | Side Qty | Rear Qty | Total | Exact Usage & Clearance Notes |
| --- | :-: | :-: | :-: | --- |
| **M3 brass heat-set inserts** (`Kadrick M3 × 5 mm`, `Ø 4.5 mm` OD; `Ø 4.0 × 5.5 mm` pocket) | 8 | 8 | **16** | Per slider (`×2`): `4` in rail ends, `3` in `carriage` gib jaw, `1` in `carriage` pinion boss |
| **M4 brass heat-set inserts** (`Kadrick M4 × 8 mm`, `Ø 5.5 mm` OD; `Ø 5.1 × 8.5 mm` pocket) | 5 | 15 | **20** | Both heads (`5×2`): `1` pawl bridge, `2` pan shelf, `2` `pan_tilt` cheek (`-X` face); Rear only (`+10`): `6` in `table_clamp` spines + `4` in `riser` rail heads |
| **`M3 × 10 mm` SHCS** *(socket-head cap screws)* | 8 | 8 | **16** | Per slider (`×2`): `4` end stops, `3` gib preload, `1` pinion retainer |
| **`M4 × 10 mm` low-head SHCS** *(DIN 7984, head `≤ 2.8 mm`)* | — | 4 | **4** | Rear only: bolts `rail_table` onto stepped `riser` heads (`standard 4.0 mm` M4 SHCS fits too, but sticks `0.3 mm` into gear sweep near outer `±28 mm` ends) |
| **`M4 × 12 mm` SHCS** *(socket-head cap screws)* | 4 | 4 | **8** | Per head (`×2`): pan pivot (`1`), pan arc lock (`1`), tilt pivot (`1`), tilt arc lock (`1`) |
| **`M4 × 30 mm` fully-threaded SHCS** *(socket-head cap screws)* | 1 | 5 | **6** | `2×` pawl locks (head pressed into wide pocket, tip carries glued `M4` hex nut); `4×` Rear riser height locks (passed **shank-first** through `lock_thumb_cap` so `~22 mm` extends through the `16 mm` riser/keyway into the `8.5 mm` clamp M4 insert) |
| **`M4` hex nuts** *(DIN 934, `3.2 mm` tall)* | 1 | 1 | **2** | Per slider (`×2`): threaded `~1.5` turns (`~1 mm`, 1/3 of nut) onto tip of `M4 × 30 mm` SHCS and fixed with superglue (`~32.2 mm` overall from head underside to nut bottom) inside `rack_lock`'s `9.0 mm` T-slot |
| **`M8 × 90 mm` hex-head bolts** | — | 2 | **2** | Rear only: main `table_clamp` drive screws (hex heads press into `clamp_knob`) |
| **`1/4"-20 UNC × 3/8"` bolt** *(or D-ring screw)* | 1 | 1 | **2** | Per camera (`×2`): fastens `camera_cradle` straight into Uneekor's factory bracket |
| **`#8 × 1"` (or `3/4"`) pan/washer-head wood screws** | 4 | — | **4** | Side only: fastens `rail_wall` into 3/4" OSB (`Ø 4.8 mm` thru / `Ø 9.6 mm` flat cbore) |
| **`M3` wide / fender washers** (`Ø 9–12 mm`) | 1 | 1 | **2** | Per slider (`×2`): captures `pinion_knob` retaining rim inside carriage front bore |
| **`M4` flat washers** | 4 | 8 | **12** | Under `M4 × 12 mm` pan/tilt screws (`4` Side + `4` Rear) and `M4 × 30 mm` riser lock caps (`4` Rear) |
| **`M8` regular hex nuts** *(DIN 934 / ISO 4032, `13 mm` AF)* | — | 6 | **6** | Rear only: `2` captured in lower clamp jaw slots + `2` glued flush on bolt tips inside `clamp_swivel_pad` + `2` optional bottom lock nuts *(`4` total if omitting bottom lock nuts — no thin jam nut needed)* |

---

### 2.3 Tools & Consumables

- Temperature-controlled **soldering iron** with M3 & M4 brass heat-set insert tips (set near ~220–240 °C for PLA)
- **Metric hex keys / drivers:** `2.5 mm` (`M3` SHCS & `DIN 7984` `M4` low-head SHCS), `3.0 mm` (`M4` SHCS)
- **13 mm wrench or socket** (for regular `M8` bottom lock nuts)
- **Wood screw driver (`#2` Phillips / Robertson)** + level + tape measure (for OSB wall layout)
- **Small nylon zip ties** (`2.5 mm` width) for Micro-USB 3.0 strain relief
- *(Optional)* **2 mm adhesive rubber sheet** if not printing `clamp_pad` in TPU, plus stick-on circle pads for `clamp_swivel_pad` faces

---

## 3. Phase 1 — Brass Heat-Set Insert Installation

Press all **36 brass inserts** square into their pockets **before** mechanical assembly so every plastic pocket stays cool and crisp before screws go in. Each sub-step below includes a **3D insertion view** paired with a **direct face-on view facing the viewer**.

```mermaid
flowchart TB
    subgraph S["Shared Parts (x2 for Both Mounts)"]
        R["rail_wall / rail_table<br/>4x M3 inserts (2 per end)"]
        C["carriage<br/>4x M3 (3 bottom gib + 1 front boss)<br/>3x M4 (1 top pawl + 2 pan shelf)"]
        PT["pan_tilt<br/>2x M4x8 into -X cheek (8.5 mm deep)"]
    end
    subgraph T["Rear Table Parts Only"]
        TC["2x table_clamp<br/>3x M4 per front 45 deg spine = 6x M4"]
        RS["2x riser<br/>2x M4 per stepped rail head = 4x M4"]
    end
```

1. **Rails (`4× M3` per rail — `8× M3` total):** Press `2× M3` inserts into the `-X` end face and `2× M3` inserts into the `+X` end face (`END_STOP_SCREW_Z = ±25.5 mm`, `Y = 10.5 mm`, `51.0 mm` vertical spacing) until flush.

   ![Phase 1A Rail End Inserts](docs/images/05a_phase1_rail_inserts.png)

2. **Carriages (`4× M3` + `3× M4` per carriage — `8× M3` + `6× M4` total):**
   - `3× M3` into the **bottom jaw underside** (`X = -24, 0, +24 mm` along `Y = 8.0 mm`) for gib preload.
   - `1× M3` into the **front pinion retainer boss** (`21.3 mm` centered above the `Ø 31.0 mm` pinion bore).
   - `1× M4` into the **top bridge above the pawl slot** (`Z = +38.0 mm`).
   - `2× M4` into the **horizontal pan shelf top** (`pan pivot` at `Y = 37.5 mm` + `±15° pan arc lock` at `Y = 55.5 mm`, `18.0 mm` pitch).

   ![Phase 1B Carriage Inserts](docs/images/05b_phase1_carriage_inserts.png)

3. **Pan/Tilt Knuckles (`2× M4 × 8 mm` per knuckle — `4× M4` total):** Press `2×` Kadrick **`M4 × 8 mm`** inserts flush into the **`-X` inner face** of the `10.0 mm` vertical cheek (`Ø 5.1 × 8.5 mm` pockets at `Z = +31.5 mm` pivot and `+15.5 mm` lock arc above base, leaving a `1.5 mm` solid outer wall). Leave the horizontal base slots completely open.

   ![Phase 1C Pan/Tilt Knuckle Inserts](docs/images/05c_phase1_pan_tilt_inserts.png)

4. **Rear Table Clamps *(rear mount only, `3× M4` per clamp = `6× M4` total)*:** Press `3× M4` into each `table_clamp` **front `45°` keyway spine floor** at exact heights `Z = +2.0 mm` (top), `-38.0 mm` (middle), and `-72.0 mm` (bottom). Leave the lower jaw M8 screw hole empty (it captures an M8 hex nut later).

   ![Phase 1D Rear Table Clamp Inserts](docs/images/05d_phase1_table_clamp_inserts.png)

5. **Rear Slotted Risers *(rear mount only, `2× M4` per riser = `4× M4` total)*:** Press `2× M4` into each `riser` **stepped rail-mounting head** (`L = 24.0 mm` and `10.0 mm` from the end, `±7.0 mm` around the `L = 17.0 mm` rail center). Leave the long vertical adjustment slot empty.

   ![Phase 1E Rear Riser Inserts](docs/images/05e_phase1_riser_inserts.png)

6. **Press-fit all `lock_thumb_cap` knobs (`6×` total — note the two orientations!):**
   - **Pawl locks (`2×`, `M4 × 30 mm` fully-threaded):** Press the SHCS **head-first into the wide `Ø 7.05 × 3.5 mm` pocket** of the reprinted `lock_thumb_cap` so `0.5 mm` of the `4.0 mm` steel head stays proud on the open face (full `30 mm` reach down through the carriage bridge).
   - **Rear riser height locks (`4×`, `M4 × 30 mm`):** Drop the SHCS **shank-first through the `Ø 4.4 mm` bore** so the head presses into the outer `Ø 7.05 mm` pocket (`~7.8–8.5 mm` of cap collar sits under the head, leaving `~21.5–22.2 mm` of exposed shank -> `5.5–6.2 mm` thread engagement into the clamp M4 insert with `2.3–3.8 mm` bottom-out margin). *(Already-printed `4.2 mm`-pocket caps work great here without reprinting.)*

   ![Phase 1F Thumb-Cap Press-Fit Assembly](docs/images/05f_phase1_thumb_caps.png)

---

## 4. Phase 2 — Slider Carriage, Gib, Pinion & Pawl Lock *(Build 2×)*

Build both slider sub-assemblies identically (`rail_wall` for Side Wall, `rail_table` for Rear Table).

![Exploded Shared Slider Carriage Assembly](docs/images/02_carriage_exploded.png)

1. **Attach one `end_stop`:** Fasten one `end_stop` onto **one end only** of `rail_wall` / `rail_table` using `2× M3 × 10 mm` SHCS *(tip: on already-printed rails with `5.5 mm` blind end pockets, place `1–2× M3` flat washers under the head — or use `M3 × 8 mm` SHCS — so the tip does not bottom out on the pocket floor; tighten snug)*.
2. **Thread the gib preload screws partially:** Screw `3× M3 × 10 mm` screws into the `3` bottom `carriage` jaw inserts until tips protrude ~`1 mm` inside the gib channel. Back them flush for easy sliding.
3. **Install `rack_lock` zero-backlash pawl *(before sliding `carriage` onto the rail)*:**
   - With `carriage` **off** the rail, thread the `M4 × 30 mm` fully-threaded SHCS (with `lock_thumb_cap` pressed onto its head, leaving `0.5 mm` of steel head proud) down through the top M4 carriage bridge insert until ~`5 mm` of screw protrudes inside the open pawl pocket.
   - Thread **`1× M4` hex nut** **`~1.5` turns (`~1.0 mm`, about 1/3 of the nut's thickness)** onto the very bottom tip of the screw so `~2.2 mm` of the nut extends past the screw tip (`~32.2 mm` overall from underside of screw head to bottom face of nut; valid sweet spot `1.0–2.0` turns / `31.8–32.5 mm`). Put a tiny drop of superglue into the open bottom threads of the nut (keep glue off the outer hex flats) and let it cure completely (~2 min).
   - Hold `rack_lock` (`3` teeth pointing **down**, open `9.0 mm` T-slot facing **forward** away from the wall/table) and push it straight forward from the back (rail side) of `carriage` so the open T-slot hooks cleanly over the hanging `M4` screw and glued nut.
   - Turn the red cap counter-clockwise (`~3` turns) to **positively lift** `rack_lock` clear (`1.9 mm` lift, `+0.40 mm` clear above rack tips) before sliding the carriage onto the rail.
4. **Load `gib` & slide `carriage` onto the rail:**
   - Orient `gib` so its **tapered 45° bevel matches the rail's lower dovetail flank** and its **`3×` screw dimples face DOWN** toward the `3` M3 preload screws.
   - With `rack_lock` still lifted/unlocked, slide `carriage` + `gib` together onto the open end of the rail until centered near the `0` scale mark (once on the rail, `rack_lock` is 100% captured on all sides).
   - Tighten the `3× M3` gib screws **in tiny alternate turns** until all side-to-side/rocking wobble disappears while the carriage still glides smoothly by hand.
   - Test locking: turning the red cap clockwise **wedges** all `3` pawl teeth tightly into rack tooth spaces; turning counter-clockwise ~3 turns **positively lifts** them clear of the rack tips. Leave lifted/unlocked while installing the pinion.
5. **Drop in `pinion_knob` & retain:**
   - With `rack_lock` lifted, insert `pinion_knob` gear-first straight into the front `Ø 31.0 mm` bore so its `18T` involute teeth mesh smoothly with the lower rack teeth and its `30.6 mm` cylindrical journal seats in the bore.
   - Install `1× M3 × 10 mm` screw + `1× M3` wide fender washer into the front retainer boss above the bore so the washer overlaps the knob's `35.0 mm` retaining rim (`< 0.5 mm` axial float, free rotation).
6. **Close the rail:** Screw the second `end_stop` onto the open end of the rail with `2× M3 × 10 mm` screws. Test full rack travel (`±18T` wall / `±22T` table) and confirm smooth `84.8 mm/turn` gearing.

---

## 5. Phase 3 — 2-Axis Pan/Tilt Knuckle & Cradle Mechanics *(Build 2×)*

Assemble the mechanical pan/tilt stage and empty cradle **before** bolting on the Swing Optix cameras so you have unobstructed hex-key access to all four `M4` pivot and arc-lock screws.

![Phase 3 Pan Tilt Knuckle and Empty Cradle Assembly](docs/images/03a_phase3_pan_tilt_stage.png)

1. **Bolt `pan_tilt` onto `carriage`:**
   - Set `pan_tilt`'s horizontal base flat on the `carriage` pan shelf, aligning the rear round pivot hole over the inner M4 insert (`Y = 37.5 mm`) and the front curved `±15°` arc slot over the outer M4 insert (`Y = 55.5 mm`).
   - Note the engraved **`0°` center index tick** at the front edge of the pan base.
   - Install `2× M4 × 12 mm` screws with `M4` flat washers. Snug gently so `pan_tilt` can still sweep smoothly across `±15°` during final camera aiming.
2. **Bolt empty `camera_cradle` onto `pan_tilt`:**
   - Place `camera_cradle`'s flat outer `+X` plate flush against the **`-X` inner cheek face** of `pan_tilt` (so `pan_tilt`'s `10.0 mm` cheek sits on the outside `+X` of the tilt ear, `camera_cradle`'s raised **anti-twist register lips (`29.6 mm` gap)** open **inward (`-X`)**, and the small rectangular USB zip-tie slot sits at the bottom neck).
   - Align the top round tilt pivot hole (`Z = +31.5 mm` above base) and bottom curved `±15°` tilt slot (`Z = +15.5 mm`) with the `2×` Kadrick `M4 × 8 mm` cheek inserts.
   - Pass `2× M4 × 12 mm` SHCS with `M4` flat washers from the open **`-X` side** through `camera_cradle` into `pan_tilt`'s cheek (`+X`) and snug lightly so the cradle tilts smoothly `±15°`.
3. **Quick clearance check before Phase 4:** Confirm the forward `Ø 6.8 mm` `1/4"-20` hole sits in clear air with `≥ 50 mm` of unobstructed space behind the cradle seat (`52 mm` back to `pinion_knob`).

---

## 6. Phase 4 — Camera Mounting (`90°` Roll), Lenses & Cabling *(Build 2×)*

### 6.1 Mount the Uneekor Swing Optix Camera into `camera_cradle`

![Phase 4A Direct 1/4-20 Camera Mounting and 90 Degree Left Portrait Roll](docs/images/03b_phase4_camera_cradle_mount.png)

> [!IMPORTANT]
> **Check thread depth with calipers first:** `camera_cradle`'s mounting cheek is **`5.5 mm`** thick (`CAM_CRADLE_MOUNT_WALL`). Using a **`1/4"-20 × 3/8"` (`9.5 mm`) bolt** (or D-ring camera thumbscrew) gives ~`4.0 mm` of thread engagement into Uneekor's factory `1/4"-20` brass bracket. If your screw shank is longer than `10 mm`, slip a `1/4"` flat washer under the bolt head on the outside (`+X`) so the screw tip cannot bottom against the camera cube housing.

1. **Orient the camera in `90°` left portrait roll:**
   - Stand **behind** the slider looking forward in the direction the lens aims (`+Y_wall`).
   - Hold the camera with the lens pointing **forward** (`+Y_wall`) and roll the camera **90° counter-clockwise (top rotated to your LEFT, `-X`)** so Uneekor's bottom factory **`1/4"-20` brass bracket** points to your **RIGHT (`+X`)** against `camera_cradle`'s inner plate. *(Verify the bracket stays fitted square to the camera housing.)*
2. **Slide the camera cube between the anti-twist register rails:**
   - Slide the `29 × 29 mm` Swing Optix cube + `6.0 mm` factory bracket horizontally into the **`29.6 mm` gap** between `camera_cradle`'s upper and lower anti-twist walls (`21 mm` engagement along the camera body).
   - Keep the front camera face projecting **`6.0 mm` forward** past the front tips of the register rails (cradle stops cleanly behind the front bezel).
   - Center the factory bracket's threaded `1/4"-20` hole directly behind the cradle's `Ø 6.8 mm` clearance bore.
3. **Bolt from the outer `+X` cheek & test rigidity:**
   - Pass the **`1/4"-20 × 3/8"` bolt** through the `Ø 6.8 mm` hole from the open outer `+X` side and tighten firmly into Uneekor's brass bracket until the bracket clamps flush against the cradle plate.
   - Try twisting the camera slightly by hand — the upper and lower register walls lock the `90°` left portrait roll mechanically with zero sag or rotational slip.

### 6.2 Lens Clearance & Micro-USB 3.0 / PWR Strain-Relief Routing

![Phase 4B Side vs Rear Lens Clearances and 3-Point USB Cable Routing](docs/images/03c_phase4_lenses_and_cabling.png)

1. **Verify Side vs Rear lens clearance:**
   - **Side / Face-On (`2.5 mm` fisheye):** Screw the lens onto the C/CS-mount. The cradle's `6.0 mm` setback leaves the entire **`~165°` FOV (`85°` half-angle)** unobstructed across every `±15°` pan and tilt position.
   - **Rear / DTL (`3.1–8.6 mm` telephoto zoom):** Attach the zoom barrel; confirm `360°` finger clearance remains around the **focus, aperture, and zoom thumbscrews** for fine tuning later in Uneekor software.
2. **Connect right-angle Micro-USB 3.0 + 6-pin PWR:**
   - Inside the **`52 mm` clear rear corridor**, insert Uneekor's right-angle **Micro-USB 3.0** connector (snug its thumbscrew gently) and **6-pin PWR** lead into the rear camera panel. Confirm the camera's **blue/red status LED** stays clearly visible.
3. **Zip-tie 3-point strain relief (`2.5 mm` nylon cable ties):**
   - **Tie #1 (`camera_cradle` lower neck slot):** Secure the cable just below the neck so pulling downstream never loads the Micro-B socket.
   - **Leave a soft service loop (~`50–60 mm` slack)** below `pan_tilt` so sweeping `±15°` pan and `±15°` tilt never stretches the cable.
   - **Tie #2 (`carriage` lower skirt slot):** Pass a second zip tie through the bottom front skirt slot of `carriage`.
   - **Tie #3 (`end_stop` outer ear slot):** Anchor the cable off whichever rail end faces your PC (both left and right `end_stop`s have identical cable slots), leaving enough sliding loop between `carriage` and `end_stop` for full rack travel (`±85 mm` wall / `±104 mm` table).

> [!NOTE]
> **Uneekor cable rule:** Uneekor's `15 ft` and `21 ft` active USB 3.0 repeater cables cannot be extended with passive extensions. Plan wall/table routing length before anchoring mounts.

---

## 7. Phase 5 — Side (Face-On) OSB Wall Mount Installation

1. **Locate mounting position:**
   - Place the rail centered roughly opposite the golfer's hitting spot (`~5 ft` out from the ball line) at **~3.6 ft (`1.10 m`)** floor-to-centerline height on your **3/4 in (19 mm) OSB wall** (stud framing is unnecessary for this lightweight assembly, just keep screws `≥ 10 mm` away from OSB sheet edges).
2. **Pre-position & level:**
   - Slide `carriage` fully to one side (or use a stub screwdriver/driver bit extension) to expose the `4×` flat-bottom counterbored holes along `rail_wall`'s upper backplate pocket (`Y = +7.0 mm`, clear above rack teeth).
   - Hold `rail_wall` against the OSB with a bubble level across the top dovetail edge and mark the `4` screw centers.
3. **Anchor to OSB:**
   - Drive **`4× #8 × 1"` (or `3/4"`) pan- or washer-head wood screws** directly into the OSB until heads seat flat at the bottom of the `Ø 9.6 × 3.2 mm` counterbores. Do **not** over-torque into soft OSB.
4. **Verify travel:** Roll `pinion_knob` end-to-end and verify smooth carriage movement between both `end_stop`s with the fisheye lens completely clear of the OSB wall.

---

## 8. Phase 6 — Rear (DTL) Table Clamp & Reversible Riser Installation

![Rear Table Clamp and Reversible Height Riser Modes](docs/images/04_table_clamp_riser_modes.png)

### 8.1 Assemble Both C-Clamps (`2×`)

1. **Seat the top grip pad:** Press `clamp_pad` firmly into the `2.0 mm` recessed pocket on the underside of each `table_clamp` top jaw (glue with a drop of CA/superglue if using non-adhesive TPU, or apply 2 mm rubber sheet to both top pad pocket and bottom swivel foot face).
2. **Build the `M8` clamping screw & captive swivel foot:**
   - Press an **`M8 × 90 mm` hex bolt head** snugly into the `13.35 mm` hex pocket of `clamp_knob`.
   - *(Optional)* Thread `1×` **regular `M8` hex nut** all the way down the bolt shank near `clamp_knob` as a bottom vibration lock nut *(no thin jam nut needed)*.
   - Slide `1×` **regular `M8` hex nut** sideways into the lower clamp jaw's open side nut slot, then thread the `M8 × 90 mm` bolt from underneath up through the lower jaw and captured `M8` nut into the open throat.
   - Thread `1×` **regular `M8` hex nut** onto the protruding top bolt tip until **flush with the flat bolt end**, apply a tiny drop of superglue or blue threadlocker to the top tip threads only *(keep glue off the outer hex flats)*, and let cure (~2 min).
   - Slide `clamp_swivel_pad` sideways over the glued `M8` tip nut via its open T-slot, then pass a `2.5 mm` nylon zip tie *(or `1.75 mm` filament pin)* through the `Ø 3.4 mm` cross-hole across the slot mouth and snip flush so the foot is permanently captured while swiveling `360°` freely.

### 8.2 Bolt `rail_table` onto Both `riser` Heads

> [!NOTE]
> **`rail_table` pocket clearance (`3.2 mm` counterbore, `0.5 mm` gear clearance):** **`M4 × 10 mm` low-head SHCS (`DIN 7984`, `2.8 mm` head height)** sits flush below the `Y = 6.0 mm` pocket floor for full `±108 mm` end-to-end travel. If you use **standard `4.0 mm` tall `M4 × 10 mm` SHCS**, the heads sit `0.8 mm` proud of the counterbore (`0.3 mm` into the pinion/pawl gear face at `X = ±114.1 mm`), which restricts the outermost ~`28 mm` of slide travel at each end unless you shave `~0.5 mm` off those 4 screw heads or keep travel within `±80 mm` (`±17` teeth).

1. Place both `riser` stepped heads behind the left and right outer ends of `rail_table` (`X = ±114.08 mm`, aligned with the `2×` vertically stacked holes at `Z = +7.0 mm` and `-7.0 mm` — keep both risers oriented symmetrically!).
   - **Tall table (`> 3.6 ft`):** Point the long slotted tails **UP** (head at bottom) so `rail_table` hangs **below** the tabletop (`-245 mm` to `-69 mm`; `-140 mm` default).
   - **Shorter table:** Point the long slotted tails **DOWN** (head at top — flip each bar **180°**) so `rail_table` sits **above** the tabletop (`-8 mm` to `+185 mm`).
2. Thread `4× M4 × 10 mm` **low-head SHCS** *(or trimmed standard SHCS)* (`2` per side) through `rail_table`'s front pocket holes into the `riser` stepped head M4 inserts and tighten snugly.

### 8.3 Clamp to Table & Lock Target Height

1. Slip both `table_clamp` frames over the rear table edge (`10–55 mm` thickness / `1/2"`–`2"`+, `52 mm` bite depth) spaced to match the `232.9 mm` center-to-center riser spacing (`±116.4 mm` outer centers), turn both orange `clamp_knob`s until firm against the tabletop underside, then snug the optional **regular `M8` bottom lock nuts** against the lower jaws with a 13 mm wrench so vibration cannot loosen the clamps.
2. Engage both `riser` **`45°` alignment tongues** straight into the matching `45°` vertical keyways on the front spine of each `table_clamp`.
3. Select the **two** spine M4 inserts (`Z = +2, -38, -72 mm`) that both sit behind the `riser` slot at your desired camera height:
   - Pass `2× M4 × 30 mm` SHCS (inserted shank-first through `lock_thumb_cap` + `M4` flat washer) through each `riser` slot into the clamp spine inserts (`4` knobs total — engages `~5–6 mm` of the `8.5 mm` insert cleanly while the stepped head keeps `2.2–3.0 mm` clearance behind `rail_table`).
4. Use the **embossed `10 mm` scale ticks** along both `riser` bars to match left and right heights identically, verify level with a bubble level across `rail_table`, and hand-tighten all `4` red height-lock knobs.

---

## 9. Final Alignment, Pawl Locking & Troubleshooting

1. **Center at `0`:** Rotate `pinion_knob` (`84.8 mm/turn`) to position `carriage` at the **`0` center scale mark** (both rails use even tooth counts — `54T` and `62T` — so `0` lands dead-center on a rack tooth space) or slide to the exact ball/hand alignment point.
2. **Engage the pawl lock:** Turn the red carriage `lock_thumb_cap` clockwise until `rack_lock`'s 3 tapered teeth wedge out all rack-and-pinion backlash (do not force with pliers — moderate finger torque holds zero vibration at 120–180 fps).
3. **Lock Pan & Tilt (`±15°`):** Check the live **Uneekor VIEW / REFINE** camera feed (confirming portrait aspect ratio, level ball line, and uncluttered fisheye/telephoto framing), adjust `pan_tilt` and `camera_cradle`, and lock all `4× M4 × 12 mm` pan/tilt screws firmly.

### Quick Troubleshooting

| Symptom | Likely Cause | Fix |
| --- | --- | --- |
| **Carriage binds or feels rough** | Gib preload screws uneven/over-tight or rack teeth need slight break-in | Back off the `3× M3` bottom gib screws ½ turn, cycle carriage 10× end-to-end, then retighten evenly until wobble disappears. |
| **Carriage shifts slightly when locked** | `rack_lock` sitting on a tooth peak instead of valley | Unscrew cap `1` turn, nudge `pinion_knob` `< 2 mm` until pawl drops into tooth space, then tighten firmly. |
| **`pinion_knob` binds near `rail_table` ends** | Standard `4.0 mm` `M4×10` SHCS head protrudes `0.3 mm` into gear path at `X = ±114.1 mm` | Swap in **`M4 × 10 mm` low-head SHCS (`DIN 7984`, `≤ 2.8 mm`)**, file `~0.5 mm` off the 4 screw heads, or stay within `±80 mm` (`±17T`) of center. |
| **Rear camera still too high or low** | Riser needs larger shift or 180° flip | Loosen `4×` spine `lock_thumb_cap`s, switch between **Drop-Down** (`-245..-69 mm`) and **Flip-Up** (`-8..+185 mm`), and re-level using the `10 mm` ticks. |
| **Clamp vibrates loose over sessions** | Bottom regular `M8` lock nut not tightened or hard plastic jaw on slick table | Ensure `clamp_pad` (TPU/rubber) is installed on top jaw + rubber disk on `clamp_swivel_pad`, and lock the regular `M8` bottom lock nut against the lower clamp jaw. |
