"""Bake a standalone interactive viewer from the assembled STL meshes.

Run with Python 3.11, numpy, and vtk. With no arguments the input is
../checks/scene_261229_1555.json. Mesh paths are relative to the project root.
The page contains its own geometry, controls, Three.js, and third-party notice.
"""
from __future__ import annotations

import argparse
import json
from base64 import b64encode
from datetime import datetime
from pathlib import Path

import numpy as np
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkCommonDataModel import vtkPlane, vtkPlaneCollection
from vtkmodules.vtkFiltersCore import vtkPolyDataNormals, vtkTriangleFilter
from vtkmodules.vtkFiltersGeneral import vtkClipClosedSurface
from vtkmodules.vtkIOGeometry import vtkSTLReader

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
LIB = SRC / "third_party"
SLICE_Y = 0.001  # avoid coincident vertices when cutting through the shaft axis


def encode(array: np.ndarray, dtype: str) -> str:
    return b64encode(np.ascontiguousarray(array, dtype=dtype)).decode("ascii")


class Geometry:
    """Load a closed part and, where needed, make a true capped section."""

    def __init__(self, mesh: Path):
        if not mesh.is_file():
            raise FileNotFoundError(mesh)
        self.reader = vtkSTLReader()
        self.reader.SetFileName(str(mesh))
        self.reader.MergingOn()
        self.reader.Update()
        if not self.reader.GetOutput().GetNumberOfPolys():
            raise ValueError(f"Empty mesh in {mesh}")
        self.bounds = self.reader.GetOutput().GetBounds()

    def pack(self, section: bool = False) -> dict:
        data = self.reader.GetOutputPort()
        if section:
            plane = vtkPlane()
            plane.SetOrigin(0, SLICE_Y, 0)
            plane.SetNormal(0, 1, 0)
            planes = vtkPlaneCollection()
            planes.AddItem(plane)
            cut = vtkClipClosedSurface()
            cut.SetInputConnection(data)
            cut.SetClippingPlanes(planes)
            cut.SetScalarModeToLabels()
            cut.GenerateFacesOn()
            data = cut.GetOutputPort()
        triangles = vtkTriangleFilter()
        triangles.SetInputConnection(data)
        normals = vtkPolyDataNormals()
        normals.SetInputConnection(triangles.GetOutputPort())
        normals.SetFeatureAngle(33)
        normals.ComputePointNormalsOn()
        normals.SplittingOn()
        normals.Update()
        surface = normals.GetOutput()
        xyz = vtk_to_numpy(surface.GetPoints().GetData())
        nrm = vtk_to_numpy(surface.GetPointData().GetNormals())
        faces = vtk_to_numpy(surface.GetPolys().GetConnectivityArray()).reshape(-1, 3)
        if not np.isfinite(xyz).all() or not np.isfinite(nrm).all() or not len(faces):
            raise ValueError("Invalid coordinates or empty mesh")
        if section:
            cut_mask = vtk_to_numpy(surface.GetCellData().GetScalars()) > 0
            if not cut_mask.any() or np.min(xyz[:, 1]) < -0.001:
                raise ValueError("Section did not produce a cap")
            faces = np.concatenate([faces[~cut_mask], faces[cut_mask]])
            split = int((~cut_mask).sum() * 3)
        else:
            split = faces.size
        return dict(position=encode(xyz, "<f4"), normal=encode(nrm, "<f4"),
                    index=encode(faces, "<u4"), split=split)

    def variants(self, keep_whole: bool):
        _, _, low, high, _, _ = self.bounds
        if keep_whole or low >= SLICE_Y:
            return dict(whole=self.pack(), cut="whole")
        if high <= SLICE_Y:
            return dict(whole=self.pack(), cut=None)
        return dict(whole=self.pack(), cut=self.pack(section=True))


def build(scene_file: Path, destination: Path):
    scene = json.loads(scene_file.read_text(encoding="utf-8"))
    parts = scene["parts"]
    if not parts or len({p["name"] for p in parts}) != len(parts):
        raise ValueError("A nonempty scene with unique part names is required")
    for part in parts:
        geom = Geometry(ROOT / part.pop("mesh"))
        if part["motion"] not in ("fixed", "rotate", "lift", "pill"):
            raise ValueError(f"Unknown motion for {part['name']}")
        keep = part["group"] in ("bottle", "agitator", "pill", "tray")
        part.update(geom.variants(keep))
    template = (SRC / "controls_261229_1557.html").read_text(encoding="utf-8")
    library = (LIB / "three_261222_2303.js").read_text(encoding="utf-8")
    notice = (LIB / "license_261222_2303.txt").read_text(encoding="utf-8")
    packed = json.dumps(parts, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    html = template.replace("@@LICENSE@@", notice).replace("@@THREE@@", library).replace("@@PARTS@@", packed)
    with destination.open("x", encoding="utf-8") as file:
        file.write(html)
    print(f"{len(parts)} parts | {destination.stat().st_size:,} bytes | {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=ROOT / "checks" / "scene_261229_1555.json")
    parser.add_argument("--output", type=Path, default=ROOT / datetime.now().strftime("vitamin_viewer_%y%m%d_%H%M.html"))
    args = parser.parse_args()
    build(args.scene, args.output)
