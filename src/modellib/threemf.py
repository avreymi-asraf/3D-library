"""Read the project information that slicers store inside a 3MF file.

A plain 3MF holds only shapes. A project 3MF saved by Bambu Studio, OrcaSlicer or
Snapmaker Orca also holds the target printer, the filaments and which body prints
with which filament. MakerWorld and Snapmaker Space "print profiles" are such files.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

_MAX_READ = 64 * 1024 * 1024  # do not read more than this from one entry


def _read(archive: zipfile.ZipFile, name: str) -> bytes | None:
    try:
        info = archive.getinfo(name)
    except KeyError:
        return None
    if info.file_size > _MAX_READ:
        return None
    return archive.read(name)


def read_project_info(path: str | Path) -> dict | None:
    """Return what the 3MF says about printer, filaments and plates. None for other files."""
    path = Path(path)
    if path.suffix.lower() != ".3mf" or not zipfile.is_zipfile(path):
        return None

    info: dict = {"made_with": None, "is_project": False, "is_sliced": False}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()

        # Title, designer, license and the program that wrote the file.
        model_xml = _read(archive, "3D/3dmodel.model")
        if model_xml:
            head = model_xml[:200_000].decode("utf-8", "replace")
            meta = dict(re.findall(r'<metadata\s+name="([^"]+)"[^>]*>([^<]*)</metadata>', head))
            info["made_with"] = meta.get("Application")
            for key in ("Title", "Designer", "License", "Description"):
                if meta.get(key):
                    info[key.lower()] = meta[key][:300]

        # Printer and filaments of the project.
        settings = _read(archive, "Metadata/project_settings.config")
        if settings:
            try:
                data = json.loads(settings)
            except ValueError:
                data = {}
            if data:
                info["is_project"] = True
                info["printer"] = data.get("printer_model")
                info["nozzle_mm"] = _first(data.get("nozzle_diameter"))
                info["layer_height_mm"] = data.get("layer_height")
                info["supports_on"] = data.get("enable_support") in ("1", 1, True)
                colours = _as_list(data.get("filament_colour"))
                kinds = _as_list(data.get("filament_type"))
                info["filament_slots"] = [
                    {"slot": i + 1, "type": kinds[i] if i < len(kinds) else None, "color": colour}
                    for i, colour in enumerate(colours)
                ]

        # Which filament slot each object and part uses, and the plates.
        used: set[int] = set()
        config = _read(archive, "Metadata/model_settings.config")
        if config:
            try:
                root = ET.fromstring(config)
            except ET.ParseError:
                root = None
            if root is not None:
                info["is_project"] = True
                for item in root.iter("metadata"):
                    if item.get("key") == "extruder" and (item.get("value") or "").isdigit():
                        used.add(int(item.get("value")))
                info["plates"] = len(root.findall("plate")) or None

        # Colors painted onto the surface are stored on the triangles.
        painted = False
        for name in names:
            if name.endswith(".model"):
                data = _read(archive, name)
                if data and (b"paint_color" in data or b"mmu_segmentation" in data):
                    painted = True
                    for code in set(re.findall(rb'paint_color="([0-9A-Fa-f]+)"', data[:20_000_000])):
                        slot = _paint_slot(code.decode())
                        if slot:
                            used.add(slot)
        info["painted_colors"] = painted
        if used:
            info["filament_slots_used"] = sorted(used)

        # A sliced file also holds time and weight from the slicer.
        sliced = _read(archive, "Metadata/slice_info.config")
        info["is_sliced"] = any(n.endswith(".gcode") for n in names)
        if sliced:
            try:
                root = ET.fromstring(sliced)
            except ET.ParseError:
                root = None
            if root is not None:
                plates = []
                for plate in root.findall("plate"):
                    meta = {m.get("key"): m.get("value") for m in plate.findall("metadata")}
                    filaments = [
                        {"slot": _int(f.get("id")), "type": f.get("type"), "color": f.get("color"),
                         "grams": _float(f.get("used_g"))}
                        for f in plate.findall("filament")
                    ]
                    if meta.get("prediction") or filaments:
                        plates.append({
                            "plate": _int(meta.get("index")),
                            "print_minutes": round(_float(meta.get("prediction")) / 60) if meta.get("prediction") else None,
                            "grams": _float(meta.get("weight")),
                            "filaments": filaments,
                        })
                if plates:
                    info["sliced_plates"] = plates
                    slots = {f["slot"] for p in plates for f in p["filaments"] if f["slot"]}
                    if slots and not used:
                        info["filament_slots_used"] = sorted(slots)
    return info


# Bambu and Orca store the painted filament of a triangle as a short code.
_PAINT_CODES = {"4": 1, "8": 2, "0C": 3, "1C": 4, "2C": 5, "3C": 6, "4C": 7, "5C": 8,
                "6C": 9, "7C": 10, "8C": 11, "9C": 12, "AC": 13, "BC": 14, "CC": 15, "DC": 16}


def _paint_slot(code: str) -> int | None:
    return _PAINT_CODES.get(code.upper())


def _as_list(value) -> list:
    if value is None:
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _first(value):
    items = _as_list(value)
    return _float(items[0]) if items else None


def _float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _int(value) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
