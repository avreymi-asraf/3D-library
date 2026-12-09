"""Draw a model from four sides on one sheet, with its sizes written on it.

The drawing is done with numpy only, so it needs no screen and no graphics
driver. It works the same in WSL, in a cloud machine and on Windows.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

from .load import Model, load_model

PANEL = (760, 600)  # width and height of one view on the sheet, in pixels
SUPER = 2  # each view is drawn this many times larger, then shrunk, for smooth edges
MARGIN = 84  # room around the model for the size lines
HEADER = 96
CHUNK = 3_000_000  # pixels tested in one go
BACKGROUND = (250, 250, 248)
INK = (40, 44, 52)
BODY_COLORS = [(176, 190, 204), (240, 140, 58), (72, 168, 150), (150, 112, 196),
               (214, 92, 92), (120, 170, 70), (90, 140, 220), (200, 170, 60)]

_S2 = 1 / np.sqrt(2)
_CORNER_TOWARD = np.array([1.0, -1.0, 0.8]) / np.linalg.norm([1.0, -1.0, 0.8])
_CORNER_RIGHT = np.array([_S2, _S2, 0.0])
# Each view: screen right, screen up, direction toward the viewer.
VIEWS = {
    "corner": ("Corner view", np.array([_CORNER_RIGHT, np.cross(_CORNER_TOWARD, _CORNER_RIGHT), _CORNER_TOWARD]), None),
    "front": ("Front: X across, Z up", np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]]), (0, 2)),
    "side": ("Right side: Y across, Z up", np.array([[0, 1.0, 0], [0, 0, 1.0], [1.0, 0, 0]]), (1, 2)),
    "top": ("Top: X across, Y up", np.array([[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]]), (0, 1)),
}
_LIGHT = np.array([-0.35, 0.45, 0.82]) / np.linalg.norm([-0.35, 0.45, 0.82])


def render_file(path: str | Path, out: str | Path, title: str | None = None) -> Path:
    """Load a file and save its four-view sheet as a PNG."""
    return render_model(load_model(path), out, title)


def render_model(model: Model, out: str | Path, title: str | None = None) -> Path:
    vertices, faces, face_body = _joined(model)
    low, high = vertices.min(axis=0), vertices.max(axis=0)
    size = high - low
    center = (low + high) / 2.0

    # One scale for all four views, so that sizes can be compared between them.
    corners = np.array([[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])])
    room = np.array([PANEL[0] - 2 * MARGIN, PANEL[1] - 2 * MARGIN], dtype=float) * SUPER
    scale = min(
        float(np.min(room / np.maximum(np.ptp((corners - center) @ basis[:2].T, axis=0), 1e-9)))
        for _, basis, _ in VIEWS.values()
    )

    vertices, faces, face_body = _split_long_faces(vertices, faces, face_body, 96.0 / scale)
    normals = _face_normals(vertices, faces)

    sheet = Image.new("RGB", (PANEL[0] * 2, HEADER + PANEL[1] * 2), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    for index, (key, (label, basis, axes)) in enumerate(VIEWS.items()):
        panel = _draw_view(vertices, faces, face_body, normals, basis, center, scale)
        origin = (PANEL[0] * (index % 2), HEADER + PANEL[1] * (index // 2))
        sheet.paste(panel, origin)
        draw.text((origin[0] + 16, origin[1] + 12), label, fill=INK, font=_font(22))
        if axes is None:
            _draw_axes(draw, origin, basis)
        else:
            _draw_sizes(draw, origin, size, axes, scale / SUPER)

    # Lines between the views, and the header.
    width, height = sheet.size
    draw.line([(PANEL[0], HEADER), (PANEL[0], height)], fill=(205, 205, 200), width=2)
    draw.line([(0, HEADER + PANEL[1]), (width, HEADER + PANEL[1])], fill=(205, 205, 200), width=2)
    draw.line([(0, HEADER), (width, HEADER)], fill=(205, 205, 200), width=2)
    heading = title or model.path.name
    draw.text((16, 10), f"{heading}    {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm (X x Y x Z)",
              fill=INK, font=_font(28))
    x = 16
    for number, body in enumerate(model.bodies[:8]):
        color = BODY_COLORS[number % len(BODY_COLORS)]
        draw.rectangle([x, 56, x + 22, 78], fill=color, outline=INK)
        text = body.name[:28]
        draw.text((x + 30, 54), text, fill=INK, font=_font(20))
        x += 30 + int(draw.textlength(text, font=_font(20))) + 26
    if len(model.bodies) > 8:
        draw.text((x, 54), f"and {len(model.bodies) - 8} more", fill=INK, font=_font(20))

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


# ---------------------------------------------------------------- geometry

def _joined(model: Model) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    vertices, faces, face_body, offset = [], [], [], 0
    for number, body in enumerate(model.bodies):
        vertices.append(np.asarray(body.mesh.vertices, dtype=float))
        faces.append(np.asarray(body.mesh.faces, dtype=np.int64) + offset)
        face_body.append(np.full(len(body.mesh.faces), number, dtype=np.int32))
        offset += len(body.mesh.vertices)
    return np.vstack(vertices), np.vstack(faces), np.concatenate(face_body)


def _split_long_faces(vertices, faces, face_body, max_edge):
    """Cut very long triangles into shorter ones. Drawing is much faster on short ones."""
    try:
        new_vertices, new_faces, parent = trimesh.remesh.subdivide_to_size(
            vertices, faces, max_edge=max_edge, max_iter=12, return_index=True)
        return new_vertices, new_faces, face_body[parent]
    except Exception:
        return vertices, faces, face_body


def _face_normals(vertices, faces):
    a, b, c = vertices[faces[:, 0]], vertices[faces[:, 1]], vertices[faces[:, 2]]
    normals = np.cross(b - a, c - a)
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    return normals / np.maximum(length, 1e-12)


# ---------------------------------------------------------------- one view

def _draw_view(vertices, faces, face_body, normals, basis, center, scale) -> Image.Image:
    width, height = PANEL[0] * SUPER, PANEL[1] * SUPER
    camera = (vertices - center) @ basis.T
    screen_x = camera[:, 0] * scale + width / 2.0
    screen_y = height / 2.0 - camera[:, 1] * scale
    depth, face_at = _rasterize(
        np.stack([screen_x[faces], screen_y[faces]], axis=-1), camera[:, 2][faces], width, height)

    covered = face_at >= 0
    face_index = np.where(covered, face_at, 0)
    normal = normals[face_index] @ basis.T
    normal = np.where(normal[:, 2:3] < 0, -normal, normal)  # light both sides of a face
    shade = 0.34 + 0.66 * np.clip(normal @ _LIGHT, 0.0, 1.0)
    palette = np.array(BODY_COLORS, dtype=float)
    color = palette[face_body[face_index] % len(palette)] * shade[:, None]

    # Dark lines where the surface bends sharply, where depth jumps, and between bodies.
    normal_grid = normal.reshape(height, width, 3)
    depth_grid = np.where(covered, depth, -1e9).reshape(height, width)
    body_grid = np.where(covered, face_body[face_index], -1).reshape(height, width)
    edge = np.zeros((height, width), dtype=bool)
    jump = 6.0 * SUPER  # a depth step of this many pixels between neighbours is an edge
    for axis in (0, 1):
        bend = np.sum(normal_grid * np.roll(normal_grid, -1, axis=axis), axis=2) < 0.80
        step = np.abs(depth_grid - np.roll(depth_grid, -1, axis=axis)) * scale > jump
        other = body_grid != np.roll(body_grid, -1, axis=axis)
        found = (bend & (body_grid >= 0) & (np.roll(body_grid, -1, axis=axis) >= 0)) | step | other
        if axis == 0:
            found[-1, :] = False
        else:
            found[:, -1] = False
        edge |= found | np.roll(found, 1, axis=axis)

    image = np.empty((height * width, 3), dtype=float)
    image[:] = BACKGROUND
    image[covered] = color[covered]
    image = image.reshape(height, width, 3)
    image[edge] = image[edge] * 0.25 + np.array(INK) * 0.75 * 0.4
    small = image.reshape(PANEL[1], SUPER, PANEL[0], SUPER, 3).mean(axis=(1, 3))
    return Image.fromarray(np.clip(small, 0, 255).astype(np.uint8), "RGB")


def _rasterize(triangles: np.ndarray, depths: np.ndarray, width: int, height: int):
    """Find, for every pixel, the nearest triangle. Returns depth and triangle number per pixel."""
    depth = np.full(width * height, -np.inf, dtype=np.float64)
    face_at = np.full(width * height, -1, dtype=np.int64)

    x0 = np.clip(np.floor(triangles[:, :, 0].min(axis=1)).astype(np.int64), 0, width - 1)
    x1 = np.clip(np.ceil(triangles[:, :, 0].max(axis=1)).astype(np.int64), 0, width - 1)
    y0 = np.clip(np.floor(triangles[:, :, 1].min(axis=1)).astype(np.int64), 0, height - 1)
    y1 = np.clip(np.ceil(triangles[:, :, 1].max(axis=1)).astype(np.int64), 0, height - 1)
    box_w = x1 - x0 + 1
    count = box_w * (y1 - y0 + 1)

    # Work through the triangles in groups that test about CHUNK pixels each.
    group = np.cumsum(count) // CHUNK
    starts = np.flatnonzero(np.r_[True, group[1:] != group[:-1]])
    ends = np.r_[starts[1:], len(count)]
    for a, b in zip(starts, ends):
        n = count[a:b]
        total = int(n.sum())
        if total == 0:
            continue
        tri = np.repeat(np.arange(a, b), n)
        local = np.arange(total) - np.repeat(np.cumsum(n) - n, n)
        px = x0[tri] + local % box_w[tri]
        py = y0[tri] + local // box_w[tri]
        cx, cy = px + 0.5, py + 0.5

        ax, ay = triangles[tri, 0, 0], triangles[tri, 0, 1]
        bx, by = triangles[tri, 1, 0], triangles[tri, 1, 1]
        cx3, cy3 = triangles[tri, 2, 0], triangles[tri, 2, 1]
        den = (by - cy3) * (ax - cx3) + (cx3 - bx) * (ay - cy3)
        ok = np.abs(den) > 1e-12
        den = np.where(ok, den, 1.0)
        l0 = ((by - cy3) * (cx - cx3) + (cx3 - bx) * (cy - cy3)) / den
        l1 = ((cy3 - ay) * (cx - cx3) + (ax - cx3) * (cy - cy3)) / den
        l2 = 1.0 - l0 - l1
        inside = ok & (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        if not inside.any():
            continue
        tri, l0, l1, l2 = tri[inside], l0[inside], l1[inside], l2[inside]
        z = l0 * depths[tri, 0] + l1 * depths[tri, 1] + l2 * depths[tri, 2]
        pixel = py[inside] * width + px[inside]

        # Sort far to near: when two triangles hit one pixel, the near one is written last.
        order = np.argsort(z, kind="stable")
        pixel, z, tri = pixel[order], z[order], tri[order]
        chunk_depth = np.full(width * height, -np.inf)
        chunk_face = np.full(width * height, -1, dtype=np.int64)
        chunk_depth[pixel] = z
        chunk_face[pixel] = tri
        nearer = chunk_depth > depth
        depth[nearer] = chunk_depth[nearer]
        face_at[nearer] = chunk_face[nearer]
    return depth, face_at


# ---------------------------------------------------------------- labels

def _font(size: int) -> ImageFont.ImageFont:
    return ImageFont.load_default(size=size)


def _draw_sizes(draw: ImageDraw.ImageDraw, origin, size, axes, pixels_per_mm) -> None:
    """Write the width under the model and the height at its left."""
    cx, cy = origin[0] + PANEL[0] / 2.0, origin[1] + PANEL[1] / 2.0
    half_w = size[axes[0]] * pixels_per_mm / 2.0
    half_h = size[axes[1]] * pixels_per_mm / 2.0
    font = _font(22)
    blue = (30, 90, 170)

    y = cy + half_h + 26
    draw.line([(cx - half_w, y), (cx + half_w, y)], fill=blue, width=2)
    for x in (cx - half_w, cx + half_w):
        draw.line([(x, y - 8), (x, y + 8)], fill=blue, width=2)
    text = f"{'XYZ'[axes[0]]} {size[axes[0]]:.1f} mm"
    draw.text((cx - draw.textlength(text, font=font) / 2.0, y + 8), text, fill=blue, font=font)

    x = cx - half_w - 26
    draw.line([(x, cy - half_h), (x, cy + half_h)], fill=blue, width=2)
    for yy in (cy - half_h, cy + half_h):
        draw.line([(x - 8, yy), (x + 8, yy)], fill=blue, width=2)
    text = f"{'XYZ'[axes[1]]} {size[axes[1]]:.1f}"
    text_x = max(origin[0] + 4, x - 10 - draw.textlength(text, font=font))
    draw.text((text_x, cy - 12), text, fill=blue, font=font)


def _draw_axes(draw: ImageDraw.ImageDraw, origin, basis) -> None:
    """Small X, Y, Z arrows in the corner view."""
    base = np.array([origin[0] + 70.0, origin[1] + PANEL[1] - 70.0])
    for axis, color in enumerate([(200, 60, 60), (60, 150, 60), (60, 90, 200)]):
        unit = np.zeros(3)
        unit[axis] = 1.0
        screen = basis @ unit
        tip = base + np.array([screen[0], -screen[1]]) * 46.0
        draw.line([tuple(base), tuple(tip)], fill=color, width=4)
        draw.text((tip[0] + 4, tip[1] - 12), "XYZ"[axis], fill=color, font=_font(20))
