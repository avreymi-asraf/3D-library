"""Measure a model and check it against the printer.

Every number says how far to trust it: "exact" comes straight from the geometry
or the file, "estimate" is a rule of thumb that a real slice would replace.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import ConvexHull, QhullError

from .load import Model, load_model
from .printer import U1, Printer
from .threemf import read_project_info

OVERHANG_DEG = 45.0  # a face that leans out more than this needs support
FIRST_LAYER_MM = 0.3  # faces this close to the bed lie on the bed
GAP_MM = 0.3  # a face this close above another surface rests on it
MAX_RAYS = 20_000
MAX_PIECES = 40  # more loose pieces than this are not checked against each other
PLA_G_PER_CM3 = 1.24
WALL_MM = 0.9  # two walls of a 0.4 mm nozzle, and the top and bottom skins
INFILL = 0.15


def inspect_file(path: str | Path, printer: Printer = U1) -> dict:
    """Load a file and return its report."""
    return inspect_model(load_model(path), printer)


def inspect_model(model: Model, printer: Printer = U1) -> dict:
    meshes = [b.mesh for b in model.bodies]
    points = model.vertices
    low, high = points.min(axis=0), points.max(axis=0)
    size = high - low

    bodies = [_body_report(b.name, b.mesh) for b in model.bodies]
    closed = all(b["closed"] for b in bodies)
    volume_cm3 = round(sum(b["volume_cm3"] or 0.0 for b in bodies), 2) if closed else None

    report: dict = {
        "file": model.path.name,
        "format": model.path.suffix.lower().lstrip("."),
        "size_mm": {"x": _r(size[0]), "y": _r(size[1]), "z": _r(size[2])},
        "file_units": model.file_units or "not stated, read as mm",
        "units_warning": _units_warning(size, model.file_units),
        "bodies": bodies,
        "body_count": len(bodies),
        "faces": int(sum(len(m.faces) for m in meshes)),
        "closed_solid": closed,
        "volume_cm3": volume_cm3,
        "fit": fit_on_plate(points, printer),
        "as_placed_in_file": _placement_report(meshes, low),
        "filament_estimate": _filament_estimate(meshes) if closed else None,
        "project": read_project_info(model.path),
        "notes": list(model.notes),
    }
    report["colors"] = _color_report(report, printer)
    report["verdict"] = _verdict(report, printer)
    return report


# ---------------------------------------------------------------- bodies

def _body_report(name: str, mesh: trimesh.Trimesh) -> dict:
    closed = bool(mesh.is_watertight and mesh.is_winding_consistent)
    return {
        "name": name,
        "size_mm": [_r(v) for v in mesh.extents],
        "faces": int(len(mesh.faces)),
        "closed": closed,  # exact: every edge is shared by two faces
        "separate_pieces": int(mesh.body_count),
        "volume_cm3": round(abs(float(mesh.volume)) / 1000.0, 2) if closed else None,
    }


def _units_warning(size: np.ndarray, units: str | None) -> str | None:
    longest = float(size.max())
    if longest < 2.0:
        return (f"The longest side is {longest:.3g} mm. The file was probably drawn in metres or "
                "inches and must be scaled (x1000 or x25.4).")
    if longest > 2000.0:
        return f"The longest side is {longest:.0f} mm. The file probably uses another unit than mm."
    return None


# ---------------------------------------------------------------- fit

def fit_on_plate(points: np.ndarray, printer: Printer = U1) -> dict:
    """Find whether the model fits the plate: as it is, turned, or laid on another side.

    Exact for the outer shape of the model.
    """
    plate_x, plate_y, plate_z = printer.plate_mm
    hull = _hull_points(points)
    angles = np.deg2rad(np.arange(0, 180))
    cos, sin = np.cos(angles), np.sin(angles)

    best = None  # (scale, up axis, angle)
    for up in (2, 0, 1):  # Z up first: the model as it is in the file
        flat = [a for a in range(3) if a != up]
        u, v = hull[:, flat[0]], hull[:, flat[1]]
        height = float(np.ptp(hull[:, up]))
        width = np.ptp(np.outer(cos, u) - np.outer(sin, v), axis=1)
        depth = np.ptp(np.outer(sin, u) + np.outer(cos, v), axis=1)
        scale = np.minimum(np.minimum(plate_x / np.maximum(width, 1e-9), plate_y / np.maximum(depth, 1e-9)),
                           plate_z / max(height, 1e-9))
        index = 0 if scale[0] >= 1.0 else int(np.argmax(scale))
        candidate = (float(scale[index]), up, int(index), float(width[index]), float(depth[index]), height)
        if candidate[0] >= 1.0:
            best = candidate
            break
        if best is None or candidate[0] > best[0]:
            best = candidate

    scale, up, angle, width, depth, height = best
    result = {
        "plate_mm": list(printer.plate_mm),
        "fits": scale >= 1.0,
        "room_left_percent": round((scale - 1.0) * 100) if scale >= 1.0 else None,
    }
    if scale >= 1.0:
        if up == 2 and angle == 0:
            result["how"] = "as it is in the file"
        elif up == 2:
            result["how"] = f"turned {angle} degrees on the plate"
        else:
            result["how"] = f"laid on another side, with the {'XYZ'[up]} axis pointing up" + (
                f", turned {angle} degrees" if angle else "")
        result["tight"] = scale < 1.02
    else:
        result["how"] = "does not fit in any position"
        result["scale_to_fit_percent"] = int(np.floor(scale * 100))
    result["footprint_mm"] = [_r(width), _r(depth), _r(height)]
    return result


def _hull_points(points: np.ndarray) -> np.ndarray:
    if len(points) < 5:
        return points
    try:
        return points[ConvexHull(points).vertices]
    except QhullError:  # flat or degenerate shapes
        return points


# ---------------------------------------------------------------- placement

def _placement_report(meshes: list[trimesh.Trimesh], low: np.ndarray) -> dict:
    """Bed contact and overhangs for the position the model has in the file. Estimates."""
    bed_z = float(low[2])
    limit = -np.cos(np.deg2rad(OVERHANG_DEG))
    total_area = contact = overhang = 0.0
    notes: set[str] = set()

    # Loose pieces inside one body (a plate of parts in one STL) are checked one by one,
    # so that a piece standing on another piece counts as resting on it.
    pieces: list[trimesh.Trimesh] = []
    for mesh in meshes:
        parts = mesh.split(only_watertight=False) if mesh.body_count > 1 else [mesh]
        pieces.extend(parts if 1 < len(parts) <= MAX_PIECES else [mesh])
    if len(pieces) > MAX_PIECES:
        pieces = meshes
    meshes = pieces

    for number, mesh in enumerate(meshes):
        normals = mesh.face_normals
        areas = mesh.area_faces
        # A point inside each face, a little off its middle: a ray from the exact middle
        # can run along an edge of the surface below and miss it.
        points = np.einsum("fij,i->fj", mesh.triangles, [0.5, 0.3, 0.2])
        total_area += float(areas.sum())
        height = points[:, 2] - bed_z
        contact += float(areas[(height < 0.05) & (normals[:, 2] < -0.99)].sum())

        looking_down = np.flatnonzero((normals[:, 2] < limit) & (height > FIRST_LAYER_MM))
        if not len(looking_down):
            continue
        others = [m for i, m in enumerate(meshes) if i != number]
        rests, factor, note = _rests_on_something(mesh, others, points[looking_down], areas[looking_down])
        overhang += float(areas[looking_down][~rests].sum()) * factor
        if note:
            notes.add(note)

    if overhang < 20.0:
        supports = "no"
    elif overhang < 150.0:
        supports = "maybe, small areas"
    else:
        supports = "likely"

    return {
        "bed_contact_cm2": round(contact / 100.0, 2),
        "lies_flat_on_bed": contact > 20.0,
        "overhang_cm2": round(overhang / 100.0, 2),
        "overhang_percent_of_surface": round(100.0 * overhang / total_area, 1) if total_area else 0.0,
        "supports_needed": supports,
        "overhang_check": "; ".join(sorted(notes)) or "every face that looks down was checked",
        "trust": "estimate, and only for this position. Another side down can change it.",
    }


def _rests_on_something(mesh: trimesh.Trimesh, others: list[trimesh.Trimesh], points: np.ndarray,
                        areas: np.ndarray) -> tuple[np.ndarray, float, str | None]:
    """For faces that look down: is there a surface right below them?

    Two cases are not overhangs: a face that lies on another body (a color inlay,
    a part stacked on a part), and a face a hair above its own body (a thin slot).
    Returns which faces rest on something, a factor for faces that were not checked,
    and a note when the check was partial.
    """
    count = len(points)
    picked = np.arange(count)
    factor, note = 1.0, None
    rests = np.zeros(count, dtype=bool)
    if count > MAX_RAYS:  # check the biggest faces and scale the result
        picked = np.argsort(areas)[-MAX_RAYS:]
        factor = float(areas.sum() / areas[picked].sum())
        note = f"only the largest {MAX_RAYS} faces that look down were checked"
        rests[:] = True  # faces not checked are left out; the factor makes up for them
        rests[picked] = False

    down = np.tile([0.0, 0.0, -1.0], (len(picked), 1))
    try:
        # Its own body: start a hair below the face, so the face itself is not hit.
        rests[picked[_nearest_below(mesh, points[picked] - [0.0, 0.0, 1e-3], down) < GAP_MM]] = True
        # Other bodies: start a hair above, so a surface at the very same height is found.
        if others:
            other = trimesh.util.concatenate(others) if len(others) > 1 else others[0]
            rests[picked[_nearest_below(other, points[picked] + [0.0, 0.0, 1e-3], down) < GAP_MM + 1e-3]] = True
    except Exception:  # no ray engine installed, or a broken mesh
        note = "faces resting on other parts could not be checked"
    return rests, factor, note


def _nearest_below(mesh: trimesh.Trimesh, origins: np.ndarray, directions: np.ndarray) -> np.ndarray:
    nearest = np.full(len(origins), np.inf)
    hits, ray_index, _ = mesh.ray.intersects_location(origins, directions, multiple_hits=True)
    if len(hits):
        np.minimum.at(nearest, ray_index, origins[ray_index, 2] - hits[:, 2])
    return nearest


# ---------------------------------------------------------------- filament and colors

def _filament_estimate(meshes: list[trimesh.Trimesh]) -> dict:
    grams = 0.0
    for mesh in meshes:
        volume = abs(float(mesh.volume))
        shell = min(volume, float(mesh.area) * WALL_MM)
        grams += (shell + (volume - shell) * INFILL) / 1000.0 * PLA_G_PER_CM3
    return {
        "grams": round(grams, 1),
        "trust": "estimate: PLA, 2 walls, 15% infill, no supports. A slice gives the real number.",
    }


def _color_report(report: dict, printer: Printer) -> dict:
    project = report.get("project") or {}
    slots_used = project.get("filament_slots_used")
    slots = project.get("filament_slots")
    if slots_used:
        needed, source = len(slots_used), "filament slots used in the 3MF project"
    elif slots and project.get("painted_colors"):
        needed, source = len(slots), "filament slots of the 3MF project (colors are painted on)"
    elif report["body_count"] > 1:
        needed, source = report["body_count"], "one filament per body"
    elif slots:
        needed, source = len(slots), "filament slots of the 3MF project"
    else:
        needed, source = 1, "single body"
    return {
        "filaments_needed": needed,
        "counted_from": source,
        "toolheads": printer.toolheads,
        "ok": needed <= printer.toolheads,
    }


# ---------------------------------------------------------------- verdict

def _verdict(report: dict, printer: Printer) -> dict:
    problems: list[str] = []
    warnings: list[str] = []
    size = report["size_mm"]

    if report["units_warning"]:
        problems.append(report["units_warning"])
    fit = report["fit"]
    if not fit["fits"]:
        problems.append(
            f"Too big for the {printer.name} plate in any position. "
            f"Scale to {fit['scale_to_fit_percent']}% or split it.")
    elif fit["how"] != "as it is in the file":
        warnings.append(f"Fits only {fit['how']}.")
    if not report["closed_solid"]:
        open_bodies = [b["name"] for b in report["bodies"] if not b["closed"]]
        warnings.append("Not a closed solid (" + ", ".join(open_bodies[:3]) +
                        "). The slicer may repair it; check the sliced preview.")
    if not report["colors"]["ok"]:
        problems.append(f"Needs {report['colors']['filaments_needed']} filaments; "
                        f"the {printer.name} has {printer.toolheads} toolheads. Merge colors in the slicer.")
    placed = report["as_placed_in_file"]
    if placed["supports_needed"] == "likely":
        warnings.append(f"About {placed['overhang_cm2']} cm2 of overhang in this position: "
                        "supports or another side down.")
    if not placed["lies_flat_on_bed"]:
        warnings.append("Almost no flat area on the bed in this position: turn it in the slicer.")
    project = report.get("project") or {}
    if project.get("printer") and "u1" not in str(project["printer"]).lower():
        warnings.append(f"The 3MF project was made for '{project['printer']}': "
                        "open it and switch to the U1 profile before slicing.")

    status = "problem" if problems else ("check" if warnings else "ok")
    summary = f"{size['x']} x {size['y']} x {size['z']} mm, " + (
        "1 body" if report["body_count"] == 1 else f"{report['body_count']} bodies")
    return {"status": status, "summary": summary, "problems": problems, "warnings": warnings}


def _r(value: float) -> float:
    return round(float(value), 2)
