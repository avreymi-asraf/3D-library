"""Read a model file into bodies, with every size in millimetres."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import trimesh

MESH_TYPES = {".stl", ".3mf", ".obj", ".ply", ".glb", ".gltf", ".off"}
STEP_TYPES = {".step", ".stp"}

# How many millimetres one unit of the file is.
MM_PER_UNIT = {
    "millimeter": 1.0, "millimeters": 1.0, "mm": 1.0,
    "centimeter": 10.0, "centimeters": 10.0, "cm": 10.0,
    "meter": 1000.0, "meters": 1000.0, "m": 1000.0,
    "inch": 25.4, "inches": 25.4, "in": 25.4,
    "foot": 304.8, "feet": 304.8,
    "micron": 0.001, "microns": 0.001,
}


@dataclass
class Body:
    """One closed shape in the file. A multi-color model has one body per color."""

    name: str
    mesh: trimesh.Trimesh


@dataclass
class Model:
    path: Path
    bodies: list[Body]
    file_units: str | None  # what the file says, None when it says nothing
    notes: list[str] = field(default_factory=list)

    @property
    def vertices(self) -> np.ndarray:
        return np.vstack([b.mesh.vertices for b in self.bodies])


def load_model(path: str | Path) -> Model:
    """Load a mesh or STEP file. Raises ValueError with a plain message when it cannot."""
    path = Path(path)
    ext = path.suffix.lower()
    if not path.is_file():
        raise ValueError(f"No file at {path}")
    if ext not in MESH_TYPES | STEP_TYPES:
        kinds = ", ".join(sorted(MESH_TYPES | STEP_TYPES))
        raise ValueError(f"Cannot read {ext or 'this'} files. Readable: {kinds}")
    if ext in STEP_TYPES:
        try:
            import cascadio  # noqa: F401
        except ImportError as err:
            raise ValueError("STEP files need one more package: run `uv sync --extra step`") from err

    try:
        scene = trimesh.load_scene(path)
    except Exception as err:  # trimesh raises many kinds of errors for broken files
        raise ValueError(f"Could not read {path.name}: {err}") from err

    notes: list[str] = []
    units = scene.units
    scale = MM_PER_UNIT.get(str(units).lower(), 1.0) if units else 1.0
    if units and str(units).lower() not in MM_PER_UNIT:
        notes.append(f"The file uses the unit '{units}', which is not known here. Sizes are read as mm.")

    bodies: list[Body] = []
    for node in scene.graph.nodes_geometry:
        transform, geometry_name = scene.graph[node]
        geometry = scene.geometry[geometry_name]
        if not isinstance(geometry, trimesh.Trimesh) or len(geometry.faces) == 0:
            continue
        # A clean copy: vertices at the same place become one vertex, so that a
        # closed shape is seen as closed (STEP files arrive as loose faces).
        mesh = trimesh.Trimesh(vertices=geometry.vertices, faces=geometry.faces, process=True)
        mesh.apply_transform(transform)
        if scale != 1.0:
            mesh.apply_scale(scale)
        mesh.merge_vertices()
        name = str(geometry_name)
        if any(b.name == name for b in bodies):
            name = str(node)
        bodies.append(Body(name=name, mesh=mesh))

    if not bodies:
        raise ValueError(f"{path.name} holds no 3D shape")
    if ext in STEP_TYPES:
        file_units = "mm (STEP file)"  # the converter hands STEP over in metres
    else:
        file_units = str(units) if units else None
    return Model(path=path, bodies=bodies, file_units=file_units, notes=notes)
