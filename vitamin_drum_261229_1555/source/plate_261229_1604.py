"""Pack the oriented STL files as one geometry-only 3MF.

Dependencies: trimesh 5.2.6, numpy, scipy, networkx, and lxml.
All dimensions are millimeters. The dummy capsule is a separate test piece.
"""
from datetime import datetime
from io import BytesIO
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
# Lower left offsets on the plate, preserving each part's print face.
OFFSETS = {
    "left_frame": (0, 88),
    "right_frame": (74, 0),
    "plinth": (123, 121),
    "catch_tray": (74, 127),
    "front_plate": (0, 0),
    "rear_plate": (140, 33),
    "barrel": (74, 78),
    "crank": (187, 0),
    "socket": (71, 33),
    "thumbwheel": (33, 88),
    "yoke": (33, 129),
}


def build():
    scene = trimesh.Scene()
    for name, (x, y) in OFFSETS.items():
        part = trimesh.load_mesh(ROOT / "print" / f"{name}_261229_1555.stl")
        if name == "right_frame":
            part.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1]))
        part.apply_translation(np.array([x + 5, y + 5, 0]) - part.bounds[0])
        scene.add_geometry(part, geom_name=name, node_name=name)
    return scene


def verify(data, original):
    with ZipFile(BytesIO(data)) as package:
        root = ElementTree.fromstring(package.read("3D/3dmodel.model"))
        objects = root.findall("./{*}resources/{*}object")
        items = root.findall("./{*}build/{*}item")
        if root.get("unit") != "millimeter" or len(objects) != 11 or len(items) != 11:
            raise ValueError("Unexpected units, object count, or build count")
    plate = trimesh.load_scene(BytesIO(data), file_type="3mf")
    if set(plate.geometry) != set(OFFSETS) or len(plate.graph.nodes_geometry) != 11:
        raise ValueError(f"Unexpected build contents: {list(plate.geometry)}")
    for name, mesh in plate.geometry.items():
        source = original.geometry[name]
        if not mesh.is_volume or mesh.body_count != 1 or len(mesh.faces) != len(source.faces):
            raise ValueError(f"Invalid solid: {name}")
        np.testing.assert_allclose(mesh.bounds, source.bounds, atol=1e-5)
        np.testing.assert_allclose(mesh.volume, source.volume, rtol=1e-5)
        np.testing.assert_allclose(mesh.bounds[0, 2], 0, atol=1e-6)
    np.testing.assert_allclose(plate.bounds, original.bounds, atol=1e-5)
    gaps = []
    for a, b in combinations(plate.geometry.values(), 2):
        gap = np.maximum(a.bounds[0, :2] - b.bounds[1, :2], b.bounds[0, :2] - a.bounds[1, :2])
        gaps.append(np.linalg.norm(np.maximum(gap, 0)))
    if min(gaps) < 5 - 1e-6 or max(plate.extents[:2]) > 210 + 1e-6:
        raise ValueError("Layout exceeds the footprint or spacing limit")
    print(f"11 solids, {len(gaps)} pairs, minimum box clearance {min(gaps):.3f} mm")
    print(f"Bounds in mm: {plate.bounds.round(4)}")


if __name__ == "__main__":
    assembly = build()
    payload = assembly.export(file_type="3mf")
    verify(payload, assembly)
    path = ROOT / "models" / datetime.now().strftime("print_plate_%y%m%d_%H%M.3mf")
    with path.open("xb") as stream:
        stream.write(payload)
    if path.read_bytes() != payload:
        raise IOError("Saved archive differs from verified build")
    print(path)
