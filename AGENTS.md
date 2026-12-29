# AGENTS.md — Swing Optix Camera Mounts (Wall Slider Rail + Table Clamp)

Key context for AI agents (and humans) working in this repo. Read this before generating or changing any model.

## 1. Project goal

Design **3D-printable mounts** for the two **Uneekor Swing Optix** high-speed golf swing cameras in a golf simulator bay:

| Camera                                   | Mount                                                                 |
| ---------------------------------------- | --------------------------------------------------------------------- |
| **Side / face-on** (fisheye), 5 ft from ball  | **Wall-mounted slider rail (~10 in / ~254 mm)** on the OSB wall — camera slides along the rail and locks at any position |
| **Rear / down-the-line** (telephoto), 6 ft behind ball | **Table-clamped slider mount (~1 ft / ~300 mm)** — wide-range adjustable clamp on a table behind the hitting area, with its own horizontal slider for target-line alignment |

No tripod parts are reused — each camera stays on its dedicated mount, bolted directly via Uneekor's factory 1/4"-20 camera bracket into a shared 3D-printed camera cradle + 2-axis pan/tilt stage (see §2).

Deliverables for every printable part:

| Format  | Purpose                                         |
| ------- | ----------------------------------------------- |
| `.step` | Exact B-rep geometry, for CAD exchange / edits  |
| `.stl`  | Universal mesh, for any slicer                  |
| `.3mf`  | Preferred slicer format (units + metadata kept) |

All geometry is generated **from code (CadQuery)**. Never hand-edit exported files; change the source and re-export.

## 2. Hardware context

### Camera — Uneekor Swing Optix

Reference: [Swing Optix Setup Guide (PDF)](https://download.uneekor.com/docs/Swing_Optix_Setup_Guide.pdf)

- Sold as a **pair** of small machine-vision style cameras (square box body, screw-on lens):
  - **Face-on** camera with **fisheye lens**: placed **5 ft (≈1.52 m)** from the ball, square to the target line.
  - **Down-the-line (DTL)** camera with **telephoto zoom lens** (zoom / aperture / focus rings with thumbscrews): placed **6 ft (≈1.83 m)** behind the ball.
  - **Side (face-on) → wall rail; rear (DTL) → table clamp** (see §1).
- **Mounting chain (factory):** camera base ← 4 small screws ← **Uneekor camera bracket** (flat plate with a **female 1/4"-20 brass insert**). Both printed mounts bolt directly to this bracket via a 1/4"-20 screw / thumbscrew; do not modify the camera.
- **Orientation:** the guide requires the camera to be **rolled 90° to the left** (portrait / sideways) relative to the bracket-down position. The **printed camera cradle bakes in this fixed 90° roll** (bracket face vertical), mounted on a **compact 2-axis pan/tilt stage** for fine aiming.
- **Recommended height & distance:** **hip / waist height** (≈0.9–1.1 m / ~3.6 ft above floor); minimum **5 ft (1.52 m)** face-on and **6 ft (1.83 m)** DTL (optimal 3–4 m face-on and 4–5 m DTL where bay space allows). Whole body and club must be in frame, so the mount must not block the lens field of view — especially the **~165° diagonal FOV** fisheye (keep all mount/rail geometry behind the front lens plane and clear of an ~85° half-angle cone).
- **Cables:** rear-panel **Micro USB 3.0 (Micro-B)** with right-angle plug and thumbscrew lock, next to a round 6-pin **PWR** (Hirose GPIO) connector and status LED (blue = OK, red = connection fault). Supplied cables are 21 ft, 15 ft and 9 ft; the **15 ft and 21 ft cables have built-in repeaters and cannot be extended**.
  - Leave **≥ 50 mm clearance behind the camera** for the right-angle plug (`# UNVERIFIED`) and keep the LED visible.
  - Add **strain relief / cable clips** on the carriage so cable weight never hangs on the micro-USB socket, and enough slack (or a cable chain) for the full travel.
- **Dimensions & mass** (`# UNVERIFIED` — compiled from Uneekor, OEM Hikrobot 29 mm series, and retailer specs; verify bracket width, thickness and 1/4"-20 thread depth with calipers before final print):
  - **Camera body:** standard **29 × 29 × 30 mm** (`≈ 1.14"` cube) ADC12 die-cast aluminium industrial USB3 Vision housing (Swing Optix 1.0 used OEM Hikrobot `HC-CA016-10UC` / `MV-CA016-10UC`; 2.0 uses a 1/2.6" 2.3 MP 1920 × 1200, 3.0 µm global-shutter unit in the same form factor), excluding the ~5–8 mm CS-mount neck.
  - **Uneekor 1/4"-20 bracket:** ~27–29 × 18–25 × 5–7 mm anodized aluminium plate bolted to the camera base with 4 × M2 screws (stays permanently on each camera).
  - **Face-on fisheye lens (2.5 mm, CS-mount, ~165° FOV):** ~Ø 35–38 mm × 25–35 mm protruding length.
  - **DTL telephoto zoom lens (3.1–8.6 mm varifocal, CS-mount, `Mega 3.0-8.0mm` class):** ~Ø 33–40 mm barrel (+ ~8 mm radial clearance for the zoom / aperture / focus locking thumbscrews) × 40–55 mm length. Leave finger room to adjust all three rings and thumbscrews while mounted.
  - **Overall clearance envelope:** retailers list **6.0" × 4.0" × 2.0" (152 × 102 × 51 mm)**; actual assembled length (zoom lens + body + right-angle Micro-USB 3.0 plug) is ~**115–135 mm**.
  - **Mass:** Uneekor lists **10 g** bare (standard 29 × 29 × 30 mm ADC12 USB3 cameras weigh ~36–58 g bare); full assembly with bracket and lens is **~100–160 g (< 0.25 kg)**. Design stiffness for **≥ 0.5–1.0 kg** so zero-vibration rigidity, not strength, governs sizing.
- High-speed capture (global shutter, 120–180 fps) means **any vibration or wobble shows up in footage** — stiffness and zero play in the locked mount matter far more than load capacity or slide smoothness.

### Camera mount — direct 1/4"-20 cradle (no tripod parts reused)

**Decision: no tripod parts or quick-release plates are reused.** Each camera stays semi-permanently attached to its own dedicated mount (side fisheye on the wall rail, rear telephoto on the table clamp), keeping the stack shorter, stiffer, and free of quick-release latch play.

Full chain: **camera → Uneekor bracket (female 1/4"-20) ← 1/4"-20 bolt or D-ring thumbscrew through printed camera cradle → 2-axis pan/tilt knuckle → rail carriage / table clamp riser.**

Printed camera cradle requirements:

- **1/4"-20 fastener hole:** clearance hole (Ø 6.7–6.8 mm) with a flat counterbore / seat for a standard **1/4"-20 UNC** socket/hex bolt or D-ring camera thumbscrew. Size the cradle wall thickness so ~4–5 mm of thread engages the Uneekor bracket's brass insert **without bottoming out** against the camera housing (`# UNVERIFIED` — confirm bracket thread depth before assembly).
- **Anti-twist walls (positive rotational lock):** shallow raised lips / side walls registering against the Uneekor bracket or the 29 × 29 mm camera cube (~0.25–0.3 mm clearance per side) so the camera cannot twist around the single 1/4"-20 screw and is locked cleanly into its **fixed 90° left roll** (portrait orientation).
- **Clearances:** keep anti-twist walls behind the front camera face / CS-mount ring (out of the 165° fisheye FOV cone) and clear of the rear right-angle Micro-USB 3.0 plug, 6-pin PWR connector, and status LED.
- **2-axis fine aiming (~±10°–15° pan and tilt)** on both mounts to compensate for wall/table alignment and frame the golfer cleanly:
  - Keep **pan (yaw) and tilt (pitch) on two separate axes** (no printed ball joints — PLA ball sockets creep, slip, and disturb the 90° horizon roll).
  - Lock each axis positively with metal screws + heat-set inserts — e.g. a **pivot screw + curved arc-slot clamping screw** (or fine radial serrations / lock washer) for wide clamping leverage and zero play when locked.

### Wall

- Wall type: **3/4 in (≈ 19 mm) OSB (oriented strand board)** panels. Stud locations do **not** need to be targeted — 3/4" OSB alone has far more pull-out and shear strength than this lightweight (~150 g) camera + rail needs.
- **Fasteners:** screw straight into the 3/4" OSB with **wood / construction screws** — no anchors needed. Default **#8 (≈ M4) pan- or washer-head screws**, **3/4" to 1" (19–25 mm) long** (≈ rail flange thickness + 15–19 mm thread engagement in OSB), ≥ 2–3 evenly spaced screws per rail segment.
  - Model wall holes as simple evenly spaced clearance holes (Ø 4.5–5.0 mm for #8, also reusable as M4 bolt holes when mounting the rear ~300 mm rail segment to `riser.py`) with a **flat-bottom counterbore** for the screw head or washer — avoid countersunk (cone) heads, which wedge and split printed parts.
  - Keep screws ≥ 10 mm from OSB panel edges.
- **Mounting height:** **~3.6 ft (≈ 1.10 m)** above the floor, matching Uneekor's recommended waist/hip height.
- **Wall rail length:** **54 rack teeth = 254.5 mm (10.02 in)** at module 1.5 — prints as a **single one-piece rail** on the Bambu Lab H2D bed with no splice joints needed.

> Measured values go in `params.py` (see §5) with a comment `# measured YYYY-MM-DD`. Until then, mark values as `# UNVERIFIED`.

### Table (rear / DTL camera)

- The rear camera mount **clamps onto a table edge** (no permanent fixing) and carries its own **~1 ft (≈ 300 mm) horizontal slider** so the DTL camera can be aligned precisely onto the target line without moving the table.
- **Wide-range adjustable clamp (swappable across tables):** current table top is **~2 in (≈ 51 mm)** thick, and the mount may later move to a thinner table or a different surface.
  - Use a **screw C-clamp** with a printed body, a metal threaded rod or long bolt (e.g. M8 or 5/16" through a heat-set / captured nut), a **swivelling pressure pad**, and **soft pads** (TPU or rubber) on both jaws so it grips square or rounded edges across different materials without marring.
  - Size the jaw opening for **~10–65 mm** (`~3/8"` to `~2.5"`) with ~50–65 mm throat depth so it handles anything from thin shelves/tabletops up to 2"+ thick tops.
- **Rear ~1 ft (≈ 300 mm) slider — reuses the wall-rail system:** a single ~300 mm rack-and-pinion rail segment fits in one piece on the Bambu Lab H2D bed (≤ 300–320 mm) and reuses the **same carriage, pinion knob, rack lock, gib, and end stops** as the wall mount, bolted onto the table-clamp riser(s). Supporting the ~300 mm rail with **two clamps** (or a wide gusseted T-riser) prevents torsional flex at the ends of travel.
- **Height / modular riser:** a typical table is ≈ 0.72–0.76 m (below ~0.9–1.1 m hip height), and height will vary if the table changes. Keep the **riser** short, wide, and stiff (ribbed or tubular section), and make height easy to adapt (bolt-on interchangeable riser or clamped telescoping post).
- **Bump resistance:** the table sits **6 ft (≈ 1.83 m) behind the ball** and can be bumped — add a positive lock on the clamp screw (e.g. jam/lock nut + high-friction knob) and keep the rail/camera centre of mass close over the clamp footprint.

## 3. Design requirements

1. **Safety first** — the cameras sit near a person swinging a club. Nothing may come loose or fall. Use a positive lock, not just friction, and a secondary retention (end stops at both rail ends). Keep profiles low (short stand-off from the wall, short riser on the table) and out of the swing arc; check the rear camera clears the driver takeaway / follow-through, and whether the face-on position is in the line of a shanked ball and needs a guard.
2. **Rigidity** — no flex or play when locked. Prefer wide carriage footprints, preloaded or adjustable gibs, and short cantilevers from the wall.
3. **Repeatable positioning** — optional detents or a printed scale along the rail (e.g. marks for the 5 ft face-on / 6 ft DTL distances, or right- vs left-handed setups).
4. **Cable management** — integrated strain relief on the carriage and clips/channel along the rail for the USB 3.0 cable (see §2).
5. **Printability** — every part must fit the **Bambu Lab H2D** bed (single-nozzle area **325 × 320 mm**, 325 mm tall; both-nozzle area 300 × 320 mm). Both the **~10 in (≈ 254 mm) wall rail** and the **~1 ft (≈ 300 mm) rear table rail** fit as **single-piece prints**; only rails > 300–320 mm would need multi-segment joints (dowel pins / dovetail + screws).
6. **Serviceability** — use standard hardware (metric screws, heat-set inserts, 1/4"-20 where the camera interface needs it).

### Slider rail mechanism — fully printed, manual rack-and-pinion (shared by wall & table mounts)

**Purpose of sliding:**
- **Side (wall) rail:** **~10 in (≈ 254 mm, single printed piece)** horizontal rail along the OSB wall at ~3.6 ft (≈ 1.10 m) height to line the face-on camera up with the **ball / hands position** (different stances, clubs, ball positions).
- **Rear (table) rail:** **~1 ft (≈ 300 mm, single printed piece)** horizontal travel across the target line to align the DTL camera behind the ball without shifting the table.

Mechanism details (shared across both mounts):

- **Fully printed** rail — no aluminium extrusion or steel rods. Only screws, heat-set inserts and (optionally) a metal pin as pinion shaft.
- **Guide:** the carriage rides on a captive profile (dovetail or T-slot) so it can't pull away from the wall; take up play with an **adjustable gib strip** + set screws (heat-set inserts). Play matters more than friction.
- **Toothed rack & pinion (decided):** **module `m = 1.5 mm`, `20°` pressure angle, `10 mm` face width** (pitch `p = π · m ≈ 4.712 mm`, tooth depth `3.375 mm`, pitch-line tooth thickness `2.36 mm` ≈ 6 perimeters on a 0.4 mm nozzle — sturdy in PLA while keeping discrete pawl-lock steps fine at **4.71 mm**).
  - **Pinion:** **`z = 18` teeth** (zero involute undercut at 20°, compact **27.0 mm** pitch Ø / **30.0 mm** tip Ø, **84.8 mm travel per knob turn** ≈ 3 turns for full travel).
- **Positive lock — rack-engaging pawl (decided):** a **3-tooth** (`~14.1 mm` span) matching 20° pawl / wedge block on the carriage that engages directly into the rack teeth, clamped down positively by a thumbscrew into a heat-set insert (avoid relying on a PLA spring arm, which creeps). Driving the 20° pawl flanks into the rack spaces locks the carriage directly to the rail and **wedges out all gear-mesh backlash** so the camera cannot rattle (unlike a pinion-shaft lock, which still leaves pinion-to-rack backlash).
- **Print orientation:** rail segment lies on its **wall face**, teeth on the top/bottom edge so the **tooth profile lies in the XY plane** (smooth, accurate involutes; tooth bending load doesn't split layers).
- **One-piece lengths (`length = N · π · m`):** parameterize `rail.py` by tooth count `N`:
  - **Wall rail (~10 in):** **`N = 54` teeth → `254.47 mm` (`10.02 in`)**
  - **Rear table rail (~1 ft):** **`N = 62` teeth → `292.17 mm` (`11.50 in`)** — even tooth count keeps the `0` center scale mark as an exact pawl-lock position and stays `< 300 mm` so it fits **both** the Bambu Lab H2D's 325 × 320 mm single-nozzle area and its **300 × 320 mm dual-nozzle area**.
  - If a rail > 300–320 mm is ever added later, split at an integer multiple of the rack pitch (`4.712 mm`) and align with dowels/dovetail.
- **End stops** at both ends (screwed, not just glued) so the carriage can't run off.
- **Scale / index marks** embossed along the rail for repeatable positions (e.g. right- vs left-handed or per-player marks).
- Gear geometry: write a small involute rack/pinion helper, or use [`cq_gears`](https://github.com/meadiode/cq_gears) (`SpurGear`, `GearRack`) — see §4.

## 4. Tooling and environment

- **OS:** macOS
- **IDE:** Antigravity, with the **OCP CAD Viewer** extension (`ocp_vscode`) for live 3D preview
- **CAD kernel:** **CadQuery** (Python, OCCT-based)

### Python environment

The system Python (`/usr/bin/python3`, 3.9.6) does **not** have CadQuery installed. Use a project virtual environment:

```bash
python3.12 -m venv .venv            # or any Python 3.10–3.12
source .venv/bin/activate
pip install cadquery ocp_vscode
pip install git+https://github.com/meadiode/cq_gears.git@main   # optional: involute rack / pinion
```

`.venv/` is already in `.gitignore`. Select `.venv` as the interpreter in the IDE so the OCP CAD Viewer uses the same environment.

### Viewing models

```python
from ocp_vscode import show, set_port
show(part)  # sends geometry to the OCP CAD Viewer panel
```

Keep `show(...)` calls under `if __name__ == "__main__":` so modules can be imported by the export script without opening the viewer.

## 5. Repository layout (target)

```
AGENTS.md
params.py            # ALL shared dimensions, tolerances and hardware sizes (mm)
parts/               # one module per printable part, each exposing make_<part>() -> cq.Workplane
  # shared rack-and-pinion slider (used on OSB wall AND as a ~300 mm single segment on the table mount)
  rail.py            # rail segment with integrated rack + wall/riser screw holes
  carriage.py
  pinion_knob.py
  rack_lock.py       # thumbscrew-clamped multi-tooth rack pawl (zero-backlash lock)
  gib.py
  end_stop.py
  # shared camera head
  camera_cradle.py   # direct 1/4"-20 camera mount (90° portrait roll + anti-twist walls)
  pan_tilt.py        # 2-axis fine pan/tilt knuckle (~±15°) with positive screw lock
  # rear camera — table clamp & riser (supports a ~300 mm rail segment)
  table_clamp.py     # wide-range (~10–65 mm) screw C-clamp + swivelling pad
  riser.py           # stiff clamp-to-rail riser (modular/adjustable height)
assembly.py          # cq.Assembly per mount (wall rail, table clamp) in mounted position (for checking fit)
export.py            # builds every part and writes STEP / STL / 3MF into out/
out/                 # generated files (git-ignored, or committed only for releases)
  step/  stl/  3mf/
```

## 6. Coding conventions

- **Units: millimetres.** Convert imperial hardware explicitly (`IN = 25.4`).
- **Parametric:** no unexplained numbers inside part code. Every dimension comes from `params.py` or a named local constant.
- **Coordinates:** Z up. Each part is modelled **in its print orientation**, sitting on the XY plane (Z = 0 = bed). `assembly.py` moves parts into mounted position.
- Each part module exposes `make_<name>(**overrides) -> cq.Workplane` and has no side effects on import.
- Check results: `part.val().isValid()` must be `True`. Print the bounding box when changing dimensions.
- Export (in `export.py`):

  ```python
  import cadquery as cq
  cq.exporters.export(part, "out/step/carriage.step")
  cq.exporters.export(part, "out/stl/carriage.stl", tolerance=0.01, angularTolerance=0.1)
  cq.exporters.export(part, "out/3mf/carriage.3mf", tolerance=0.01, angularTolerance=0.1)
  ```

## 7. 3D printing guidelines

| Item                            | Default                                         |
| ------------------------------- | ----------------------------------------------- |
| Material                        | **PLA** (owner's choice, on hand) or **PETG** (on hand) — see notes below |
| Sliding fit clearance           | 0.25–0.35 mm per side (tune with a test coupon) |
| Press fit (dowels, bearings)    | −0.05 to 0.0 mm                                 |
| Loose fit / hole for bolt       | +0.3–0.5 mm on diameter                         |
| Min wall                        | 1.6 mm (4 perimeters at 0.4 mm nozzle for structural parts) |
| Overhangs                       | ≤ 45° without supports; add chamfers instead of bottom fillets |
| Threads                         | **Heat-set inserts** (M3/M4/M5); no printed threads on load paths (camera uses a 1/4"-20 screw into Uneekor's brass bracket insert) |
| Layer orientation               | Keep layer lines **not parallel** to the main bending/pull-out load |

When fit is uncertain, generate a small **tolerance test coupon** (`parts/test_*.py`) before printing a full part.

### Material notes (PLA default)

- Printer: **Bambu Lab H2D** (dual nozzle, 0.4 mm default). Filaments on hand: **PLA** and **PETG**. Parts will most likely be printed in **PLA**.
- PLA is fine for the camera's low load, but design around its weaknesses:
  - **Creep:** PLA slowly relaxes under constant stress. Don't rely on long-term preload in PLA (clamp jaws, gib preload, snap latches) — use metal screws into heat-set inserts and re-adjustable set screws instead of interference/spring-plastic preload.
  - **Heat:** PLA softens around 55–60 °C. Keep parts out of direct sun / hot projector exhaust; a hot garage bay in summer is a risk. If it gets hot, print the same files in PETG.
  - **Brittleness:** add fillets at tooth roots and inside corners; avoid thin cantilever latches.
- Recommended PETG candidates (if any part shows creep or cracking): **table clamp body / jaws** (sustained clamp force), **rack lock pawl**.
- With dual nozzles, PETG can be used as a **support interface for PLA** (they don't bond), giving clean supported faces.

## 8. Open questions (remove once decided and documented above)

_None currently — all initial design parameters are decided and documented in §§1–7._
