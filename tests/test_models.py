"""Measuring and drawing, on shapes made here so the right answer is known."""

import json
import zipfile

import numpy as np
import pytest
import trimesh
from PIL import Image

from modellib.analyze import inspect_file
from modellib.cli import main
from modellib.load import load_model
from modellib.render import render_file
from modellib.threemf import read_project_info


def save(tmp_path, name, *meshes):
    path = tmp_path / name
    trimesh.util.concatenate(list(meshes)).export(path)
    return path


def box(size, at=(0, 0, 0)):
    mesh = trimesh.creation.box(size)
    mesh.apply_translation(np.array(at) + [0, 0, size[2] / 2])
    return mesh


def test_box_is_measured(tmp_path):
    report = inspect_file(save(tmp_path, "box.stl", box((60, 30, 10))))
    assert report["size_mm"] == {"x": 60.0, "y": 30.0, "z": 10.0}
    assert report["closed_solid"] and report["volume_cm3"] == 18.0
    assert report["fit"]["fits"] and report["fit"]["how"] == "as it is in the file"
    assert report["as_placed_in_file"]["bed_contact_cm2"] == 18.0
    assert report["as_placed_in_file"]["supports_needed"] == "no"
    assert report["verdict"]["status"] == "ok"


def test_long_part_fits_only_on_the_diagonal(tmp_path):
    report = inspect_file(save(tmp_path, "long.stl", box((350, 20, 20))))
    assert report["fit"]["fits"] and "turned 45 degrees" in report["fit"]["how"]
    assert report["verdict"]["status"] == "check"


def test_tall_part_fits_laid_down(tmp_path):
    report = inspect_file(save(tmp_path, "tall.stl", box((20, 20, 300))))
    assert report["fit"]["fits"] and "laid on another side" in report["fit"]["how"]


def test_too_big(tmp_path):
    report = inspect_file(save(tmp_path, "big.stl", box((500, 30, 30))))
    assert not report["fit"]["fits"] and report["fit"]["scale_to_fit_percent"] == 72  # on the diagonal
    assert report["verdict"]["status"] == "problem"


def test_file_in_metres_is_flagged(tmp_path):
    report = inspect_file(save(tmp_path, "metre.stl", box((0.06, 0.03, 0.01))))
    assert "metres or inches" in report["units_warning"]
    assert report["verdict"]["status"] == "problem"


def test_open_mesh_is_flagged(tmp_path):
    mesh = box((20, 20, 20))
    mesh.faces = mesh.faces[:-2]
    report = inspect_file(save(tmp_path, "open.stl", mesh))
    assert not report["closed_solid"] and report["volume_cm3"] is None
    assert report["verdict"]["status"] == "check"


def test_overhang_and_resting_parts(tmp_path):
    plate = box((60, 60, 2))
    resting = inspect_file(save(tmp_path, "resting.stl", plate, box((20, 20, 10), at=(7, 3, 2))))
    floating = inspect_file(save(tmp_path, "floating.stl", plate, box((20, 20, 10), at=(7, 3, 12))))
    assert resting["as_placed_in_file"]["overhang_cm2"] == 0.0
    assert floating["as_placed_in_file"]["overhang_cm2"] == 4.0
    assert floating["as_placed_in_file"]["supports_needed"] == "likely"
    assert floating["bodies"][0]["separate_pieces"] == 2


def test_two_bodies_in_a_3mf_need_two_filaments(tmp_path):
    scene = trimesh.Scene()
    scene.add_geometry(box((40, 20, 3)), geom_name="F1-base")
    scene.add_geometry(box((10, 10, 1), at=(0, 0, 3)), geom_name="F2-logo")
    path = tmp_path / "tag.3mf"
    scene.export(path)
    report = inspect_file(path)
    assert report["body_count"] == 2 and report["colors"]["filaments_needed"] == 2
    assert report["colors"]["ok"]
    assert report["as_placed_in_file"]["overhang_cm2"] == 0.0  # the logo rests on the base


def test_slicer_project_info_is_read(tmp_path):
    """A 3MF saved by Bambu Studio or Orca carries the printer and the filaments.

    This file is built by hand in the layout those slicers use. A real downloaded
    project has not been tried yet.
    """
    plain = tmp_path / "plain.3mf"
    scene = trimesh.Scene()
    scene.add_geometry(box((40, 20, 3)), geom_name="part")
    scene.export(plain)
    project = tmp_path / "project.3mf"
    with zipfile.ZipFile(plain) as source, zipfile.ZipFile(project, "w") as target:
        for item in source.infolist():
            target.writestr(item, source.read(item.filename))
        target.writestr("Metadata/project_settings.config", json.dumps({
            "printer_model": "Bambu Lab A1 mini", "nozzle_diameter": ["0.4"], "layer_height": "0.2",
            "enable_support": "0", "filament_type": ["PLA"] * 6,
            "filament_colour": ["#FFFFFF", "#000000", "#FF0000", "#00FF00", "#0000FF", "#FFFF00"]}))
        target.writestr("Metadata/model_settings.config", """<?xml version="1.0"?><config>
            <object id="1"><metadata key="name" value="part"/><metadata key="extruder" value="1"/>
              <part id="1" subtype="normal_part"><metadata key="extruder" value="2"/></part>
              <part id="2" subtype="normal_part"><metadata key="extruder" value="3"/></part>
              <part id="3" subtype="normal_part"><metadata key="extruder" value="5"/></part>
              <part id="4" subtype="normal_part"><metadata key="extruder" value="6"/></part>
            </object><plate><metadata key="plater_id" value="1"/></plate></config>""")

    assert read_project_info(plain)["is_project"] is False
    info = read_project_info(project)
    assert info["printer"] == "Bambu Lab A1 mini" and info["nozzle_mm"] == 0.4 and info["plates"] == 1
    assert info["filament_slots_used"] == [1, 2, 3, 5, 6]

    report = inspect_file(project)
    assert report["colors"]["filaments_needed"] == 5 and not report["colors"]["ok"]
    assert report["verdict"]["status"] == "problem"
    assert any("Bambu Lab A1 mini" in w for w in report["verdict"]["warnings"])


def test_unreadable_files_give_a_plain_error(tmp_path):
    with pytest.raises(ValueError, match="No file"):
        load_model(tmp_path / "missing.stl")
    note = tmp_path / "note.txt"
    note.write_text("hello")
    with pytest.raises(ValueError, match="Cannot read"):
        load_model(note)


def test_picture_shows_the_model(tmp_path):
    scene = trimesh.Scene()
    scene.add_geometry(box((60, 30, 10)), geom_name="base")
    scene.add_geometry(box((10, 10, 4), at=(0, 0, 10)), geom_name="knob")
    path = tmp_path / "part.3mf"
    scene.export(path)
    image = Image.open(render_file(path, tmp_path / "part.png")).convert("RGB")
    assert image.size == (1520, 1296)
    # Top view, lower right panel: the knob (second body, orange) sits in the middle of the base (grey).
    centre = image.getpixel((760 + 380, 96 + 600 + 300))
    base = image.getpixel((760 + 380 + 150, 96 + 600 + 300))
    corner = image.getpixel((760 + 20, 96 + 600 + 580))
    assert centre[0] > centre[2] + 60  # orange
    assert abs(base[0] - base[2]) < 40 and base != corner  # grey, and not background
    assert corner == (250, 250, 248)


def test_command_line(tmp_path, capsys):
    path = save(tmp_path, "box.stl", box((60, 30, 10)))
    assert main(["inspect", str(path)]) == 0
    assert "60.0 x 30.0 x 10.0 mm" in capsys.readouterr().out
    assert main(["inspect", str(save(tmp_path, "big.stl", box((500, 30, 30))))]) == 3
    assert main(["render", str(path), "-o", str(tmp_path / "v.png")]) == 0
    assert (tmp_path / "v.png").is_file()
    assert main(["inspect", str(tmp_path / "nothing.stl")]) == 1
    assert main(["sources"]) == 0
    assert "Printables" in capsys.readouterr().out
