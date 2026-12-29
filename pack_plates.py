"""Pack printable parts onto Bambu Lab H2D build plates and export multi-object `.3mf` files.

Unlike CadQuery's built-in `ThreeMFWriter` (which wraps multiple solids inside a single
compound component), this module writes each unique part mesh as its own named `<object>`
and places every part copy as an independent `<build><item>` with its `(X, Y, 0)` transform
and optional 90-degree Z rotation. Bambu Studio imports every item as an individual movable,
per-object configurable part pre-arranged on the 300 x 320 mm H2D dual-nozzle bed.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile
import cadquery as cq

import params

PLATES_DIR = Path(__file__).resolve().parent / "out" / "plates"

SIDE_MOUNT_QUANTITIES: dict[str, int] = {
    "rail_wall": 1,
    "carriage": 1,
    "gib": 1,
    "pinion_knob": 1,
    "rack_lock": 1,
    "lock_thumb_cap": 1,
    "end_stop": 2,
    "pan_tilt": 1,
    "camera_cradle": 1,
}

REAR_MOUNT_QUANTITIES: dict[str, int] = {
    "rail_table": 1,
    "riser": 2,
    "table_clamp": 2,
    "carriage": 1,
    "gib": 1,
    "pinion_knob": 1,
    "rack_lock": 1,
    "lock_thumb_cap": 5,  # 1 pawl lock + 4 height-lock knobs
    "end_stop": 2,
    "pan_tilt": 1,
    "camera_cradle": 1,
    "clamp_knob": 2,
    "clamp_swivel_pad": 2,
}

ALL_RIGID_QUANTITIES: dict[str, int] = {}
for _src in (SIDE_MOUNT_QUANTITIES, REAR_MOUNT_QUANTITIES):
    for _k, _v in _src.items():
        ALL_RIGID_QUANTITIES[_k] = ALL_RIGID_QUANTITIES.get(_k, 0) + _v

TEST_COUPON_QUANTITIES: dict[str, int] = {
    "test_fit_coupon": 1,
    "gib": 1,
    "rack_lock": 1,
}

TPU_PAD_QUANTITIES: dict[str, int] = {
    "clamp_pad": 2,
}


@dataclass(frozen=True)
class PartMesh:
    """Tessellated single-part mesh centered at XY=(0, 0) and sitting on Z=0."""

    name: str
    xlen: float
    ylen: float
    zlen: float
    vertices: list[tuple[float, float, float]]
    triangles: list[tuple[int, int, int]]


@dataclass(frozen=True)
class PlacedItem:
    """One placed instance of a PartMesh on a build plate (bed coords [0..bed_x, 0..bed_y])."""

    part_name: str
    x0: float          # min X on bed (mm)
    y0: float          # min Y on bed (mm)
    w: float           # placed X span (mm)
    h: float           # placed Y span (mm)
    rotated_90: bool   # True = +90 deg Z rotation


class _MaxRectsBin:
    """2D MaxRects rectangle bin packer (Best-Short-Side-Fit with 90-deg rotation)."""

    def __init__(self, width: float, height: float) -> None:
        self.width = width
        self.height = height
        self.free_rects: list[tuple[float, float, float, float]] = [(0.0, 0.0, width, height)]

    def insert(self, w: float, h: float) -> tuple[float, float, bool] | None:
        best_score = (float("inf"), float("inf"))
        best_rect: tuple[float, float, float, float, bool] | None = None

        for fx, fy, fw, fh in self.free_rects:
            for rot, (pw, ph) in ((False, (w, h)), (True, (h, w))):
                if pw <= fw + 1e-6 and ph <= fh + 1e-6:
                    leftover_h = abs(fw - pw)
                    leftover_v = abs(fh - ph)
                    short_side = min(leftover_h, leftover_v)
                    long_side = max(leftover_h, leftover_v)
                    score = (short_side, long_side)
                    if score < best_score:
                        best_score = score
                        best_rect = (fx, fy, pw, ph, rot)

        if best_rect is None:
            return None

        px, py, pw, ph, rot = best_rect
        self._split_and_prune((px, py, pw, ph))
        return px, py, rot

    def _split_and_prune(self, used: tuple[float, float, float, float]) -> None:
        ux, uy, uw, uh = used
        ux2, uy2 = ux + uw, uy + uh
        new_free: list[tuple[float, float, float, float]] = []

        for fx, fy, fw, fh in self.free_rects:
            fx2, fy2 = fx + fw, fy + fh
            if ux >= fx2 - 1e-6 or ux2 <= fx + 1e-6 or uy >= fy2 - 1e-6 or uy2 <= fy + 1e-6:
                new_free.append((fx, fy, fw, fh))
                continue
            if ux > fx + 1e-6:
                new_free.append((fx, fy, ux - fx, fh))
            if ux2 < fx2 - 1e-6:
                new_free.append((ux2, fy, fx2 - ux2, fh))
            if uy > fy + 1e-6:
                new_free.append((fx, fy, fw, uy - fy))
            if uy2 < fy2 - 1e-6:
                new_free.append((fx, uy2, fw, fy2 - uy2))

        # Prune rectangles wholly contained inside another free rectangle
        pruned: list[tuple[float, float, float, float]] = []
        for i, a in enumerate(new_free):
            ax1, ay1, aw, ah = a
            ax2, ay2 = ax1 + aw, ay1 + ah
            if aw <= 1e-4 or ah <= 1e-4:
                continue
            contained = False
            for j, b in enumerate(new_free):
                if i == j:
                    continue
                bx1, by1, bw, bh = b
                if ax1 >= bx1 - 1e-6 and ay1 >= by1 - 1e-6 and ax2 <= bx1 + bw + 1e-6 and ay2 <= by1 + bh + 1e-6:
                    contained = True
                    break
            if not contained:
                pruned.append(a)
        self.free_rects = pruned


def _tessellate_part(
    name: str,
    builder: Callable[[], cq.Workplane],
    tolerance: float = 0.01,
    angular_tolerance: float = 0.1,
) -> PartMesh:
    """Build and tessellate a single part centered at XY=(0, 0) with Zmin=0."""
    wp = builder()
    solid = wp.val()
    bb = solid.BoundingBox()
    cx = 0.5 * (bb.xmin + bb.xmax)
    cy = 0.5 * (bb.ymin + bb.ymax)
    cz = bb.zmin

    raw_verts, raw_tris = solid.tessellate(tolerance, angular_tolerance)
    verts = [(float(v.x - cx), float(v.y - cy), float(v.z - cz)) for v in raw_verts]
    tris = [(int(t[0]), int(t[1]), int(t[2])) for t in raw_tris]
    return PartMesh(
        name=name,
        xlen=float(bb.xlen),
        ylen=float(bb.ylen),
        zlen=float(bb.zlen),
        vertices=verts,
        triangles=tris,
    )


def pack_items_to_plates(
    quantities: dict[str, int],
    meshes: dict[str, PartMesh],
    bed_x: float = params.BED_DUAL_X,
    bed_y: float = params.BED_DUAL_Y,
    margin: float = params.PLATE_BED_MARGIN,
    gap: float = params.PLATE_PART_GAP,
) -> list[list[PlacedItem]]:
    """Pack all requested part instances onto the minimum number of H2D plates."""
    items: list[str] = []
    for name, count in quantities.items():
        items.extend([name] * count)

    # Sort largest-first (max dimension, then area, then name) for tightest packing
    items.sort(
        key=lambda n: (max(meshes[n].xlen, meshes[n].ylen), meshes[n].xlen * meshes[n].ylen, n),
        reverse=True,
    )

    usable_w = bed_x - 2.0 * margin + gap
    usable_h = bed_y - 2.0 * margin + gap

    bins: list[_MaxRectsBin] = []
    plates: list[list[PlacedItem]] = []

    for name in items:
        m = meshes[name]
        req_w = m.xlen + gap
        req_h = m.ylen + gap
        if min(m.xlen, m.ylen) > min(bed_x - 2.0 * margin, bed_y - 2.0 * margin) + 1e-6 or max(m.xlen, m.ylen) > max(bed_x - 2.0 * margin, bed_y - 2.0 * margin) + 1e-6:
            raise ValueError(f"Part '{name}' ({m.xlen:.1f}x{m.ylen:.1f} mm) exceeds plate margin envelope")

        placed = None
        for idx, b in enumerate(bins):
            res = b.insert(req_w, req_h)
            if res is not None:
                px, py, rot = res
                pw = m.ylen if rot else m.xlen
                ph = m.xlen if rot else m.ylen
                plates[idx].append(PlacedItem(name, px, py, pw, ph, rot))
                placed = True
                break

        if not placed:
            nb = _MaxRectsBin(usable_w, usable_h)
            res = nb.insert(req_w, req_h)
            if res is None:
                raise RuntimeError(f"Failed to place '{name}' ({req_w:.1f}x{req_h:.1f} mm) on fresh plate")
            px, py, rot = res
            pw = m.ylen if rot else m.xlen
            ph = m.xlen if rot else m.ylen
            bins.append(nb)
            plates.append([PlacedItem(name, px, py, pw, ph, rot)])

    # Recenter each plate's bounding box cleanly inside [0..bed_x, 0..bed_y]
    centered_plates: list[list[PlacedItem]] = []
    for plate in plates:
        min_x = min(it.x0 for it in plate)
        max_x = max(it.x0 + it.w for it in plate)
        min_y = min(it.y0 for it in plate)
        max_y = max(it.y0 + it.h for it in plate)
        dx = 0.5 * bed_x - 0.5 * (min_x + max_x)
        dy = 0.5 * bed_y - 0.5 * (min_y + max_y)
        centered_plates.append(
            [PlacedItem(it.part_name, it.x0 + dx, it.y0 + dy, it.w, it.h, it.rotated_90) for it in plate]
        )

    return centered_plates


def write_plate_3mf(
    placed_items: Iterable[PlacedItem],
    meshes: dict[str, PartMesh],
    out_path: Path,
) -> None:
    """Write a multi-object standard 3MF file where every placed part is a separate named item."""
    items = list(placed_items)
    used_names = sorted({it.part_name for it in items})

    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        '</Relationships>'
    )
    types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '</Types>'
    )

    model = ET.Element(
        "model",
        {
            "xml:lang": "en-US",
            "xmlns": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
            "unit": "millimeter",
        },
    )
    ET.SubElement(model, "metadata", name="Application").text = "SwingOptix Plate Packer"
    ET.SubElement(model, "metadata", name="CreationDate").text = datetime.now().isoformat()

    resources = ET.SubElement(model, "resources")
    name_to_id: dict[str, str] = {}

    for idx, name in enumerate(used_names, start=1):
        obj_id = str(idx)
        name_to_id[name] = obj_id
        m = meshes[name]

        obj_el = ET.SubElement(resources, "object", id=obj_id, name=name, type="model")
        mesh_el = ET.SubElement(obj_el, "mesh")
        verts_el = ET.SubElement(mesh_el, "vertices")
        for vx, vy, vz in m.vertices:
            ET.SubElement(verts_el, "vertex", x=f"{vx:.5f}", y=f"{vy:.5f}", z=f"{vz:.5f}")
        tris_el = ET.SubElement(mesh_el, "triangles")
        for v1, v2, v3 in m.triangles:
            ET.SubElement(tris_el, "triangle", v1=str(v1), v2=str(v2), v3=str(v3))

    build = ET.SubElement(model, "build")
    for it in items:
        tx = it.x0 + 0.5 * it.w
        ty = it.y0 + 0.5 * it.h
        if it.rotated_90:
            # +90 deg Z rotation in 3MF row-major 4x3 affine matrix
            t_str = f"0 1 0 -1 0 0 0 0 1 {tx:.4f} {ty:.4f} 0"
        else:
            t_str = f"1 0 0 0 1 0 0 0 1 {tx:.4f} {ty:.4f} 0"
        ET.SubElement(build, "item", objectid=name_to_id[it.part_name], transform=t_str)

    model_xml = ET.tostring(model, xml_declaration=True, encoding="utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(out_path, "w", ZIP_DEFLATED) as zf:
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("[Content_Types].xml", types_xml)
        zf.writestr("3D/3dmodel.model", model_xml)


def pack_all_plates(
    builders: dict[str, Callable[[], cq.Workplane]] | None = None,
    plates_dir: Path = PLATES_DIR,
    bed_x: float = params.BED_DUAL_X,
    bed_y: float = params.BED_DUAL_Y,
) -> dict[str, list[PlacedItem]]:
    """Build and export all packed H2D multi-object `.3mf` plates."""
    if builders is None:
        from export import PART_BUILDERS
        builders = PART_BUILDERS

    # Tessellate every needed part once
    all_needed = (
        set(SIDE_MOUNT_QUANTITIES)
        | set(REAR_MOUNT_QUANTITIES)
        | set(TEST_COUPON_QUANTITIES)
        | set(TPU_PAD_QUANTITIES)
    )
    meshes = {name: _tessellate_part(name, builders[name]) for name in sorted(all_needed)}

    jobs: list[tuple[str, dict[str, int]]] = [
        ("h2d_side_mount_plate", SIDE_MOUNT_QUANTITIES),
        ("h2d_rear_mount_plate", REAR_MOUNT_QUANTITIES),
        ("h2d_max_pack_plate", ALL_RIGID_QUANTITIES),
        ("h2d_test_coupon_plate", TEST_COUPON_QUANTITIES),
        ("h2d_tpu_pads_plate", TPU_PAD_QUANTITIES),
    ]

    # Remove stale numbered plates before writing fresh ones
    plates_dir.mkdir(parents=True, exist_ok=True)
    for old_file in plates_dir.glob("*.3mf"):
        old_file.unlink()

    exported: dict[str, list[PlacedItem]] = {}
    bed_area = bed_x * bed_y

    print()
    print(f"{'H2D Plate (.3mf)':<28} | {'Items':>5} | {'Span X x Y (mm)':>17} | {'Fill %':>6}")
    print("-" * 68)

    for base_name, qty_map in jobs:
        packed_plates = pack_items_to_plates(qty_map, meshes, bed_x=bed_x, bed_y=bed_y)
        for idx, plate_items in enumerate(packed_plates, start=1):
            fname = f"{base_name}.3mf" if len(packed_plates) == 1 else f"{base_name}{idx}.3mf"
            out_file = plates_dir / fname
            write_plate_3mf(plate_items, meshes, out_file)
            exported[fname] = plate_items

            span_x = max(i.x0 + i.w for i in plate_items) - min(i.x0 for i in plate_items)
            span_y = max(i.y0 + i.h for i in plate_items) - min(i.y0 for i in plate_items)
            used_area = sum(i.w * i.h for i in plate_items)
            print(
                f"{fname:<28} | {len(plate_items):>5} | {span_x:7.1f} x {span_y:7.1f} | {100.0 * used_area / bed_area:5.1f}%"
            )

    return exported


if __name__ == "__main__":
    pack_all_plates()
