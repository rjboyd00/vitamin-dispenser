"""Portable closed-box stress test for independently scaled rigid convex meshes."""
import csv
import ctypes as ct
from functools import lru_cache
import gzip
from itertools import product
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial import ConvexHull

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT.parent / 'library'))
from catalog_261231_1610 import Catalog

BASE = ROOT / 'pocket_assignments_261231_1731.csv.gz'
WALL = .50
GUARD = 1e-5
EPS = 2e-6


class Library:
    def __init__(self):
        self.catalog = Catalog(extended=True)
        self.raw = np.array([np.ptp(self.body(i), axis=0) for i in range(len(self.catalog.rows))])
        self.d = np.sort(self.raw, axis=1)[:, ::-1]
        cores = np.load(ROOT / 'cores_261231_1657.npy', allow_pickle=False)
        assert np.array_equal(cores[:, :3], self.raw)
        self.ratios = cores[:, 3:]
        with gzip.open(BASE, 'rt', newline='') as inp:
            rows = list(csv.DictReader(inp))
        assert len(rows) == len(self.d) == 12684
        for i, row in enumerate(rows):
            assert int(row['row_id']) == i and int(row['mesh_id']) == self.catalog.rows[i]['mesh_id']
        self.original = np.array([[float(row['d7_' + key + '_mm'])
                                   for key in ('length', 'width', 'depth')] for row in rows])
        assert np.min(self.original - .10 - self.d) >= WALL
        self.axes = [r['pill_axes_in_box_order'] for r in rows]

    def body(self, i):
        v = self.catalog.vertices(i).astype(float)[:, [2, 0, 1]]
        return v - .5 * (v.max(0) + v.min(0))

    @lru_cache(maxsize=2048)
    def normals(self, i):
        p = ConvexHull(self.body(i)).equations
        assert p[:, 3].max() < 0
        return p[:, :3] / -p[:, 3:4]

    def audit(self):
        """Validate every ellipsoid against an independent hull of the archived vertices."""
        highest = max(np.linalg.norm(self.normals(i) * (.5 * spans * self.ratios[i]), axis=1).max()
                      for i, spans in enumerate(self.raw))
        assert highest < 1 - 1e-7
        return float(highest)

    @lru_cache(maxsize=3000)
    def common_polytope(self, i, variation):
        # For n·x<=1, membership after diagonal scaling is (D^-1 n)·x<=1.
        # The eight endpoint vectors suffice for the full interval of reciprocal scales.
        spans = self.raw[i]
        inv = spans / (spans + variation * np.array(list(product((-1., 1.), repeat=3))))
        reflections = np.array(list(product((-1., 1.), [1.], (-1., 1.))))
        transforms = (inv[:, None, :] * reflections[None, :, :]).reshape(-1, 3)
        p = (self.normals(i)[:, None, :] * transforms[None, :, :]).reshape(-1, 3)
        # Rounding contributes <= 1.5e-9 to dot products in a <40 mm box.
        # A 1e-7 inward allowance covers it. Remove redundant halfspaces via the polar.
        tightened = np.unique(np.round(p, 11), axis=0) * 1.0000001
        dual = ConvexHull(tightened)
        assert dual.equations[:, 3].max() < 0
        vertices = dual.equations[:, :3] / -dual.equations[:, 3:4]
        vertices = np.unique(np.round(vertices, 10), axis=0) * .99999995
        planes = tightened[dual.vertices]
        # Each vertex used as a support constraint is strictly inside the common body.
        assert (planes @ vertices.T).max() < 1
        # Check that removed rows are also valid on the actual computed polar vertices.
        assert (p @ (dual.equations[:, :3] / -dual.equations[:, 3:4]).T).max() <= .99999999
        return np.ascontiguousarray(vertices), np.ascontiguousarray(planes)


def load_solver():
    """Compile the two existing interval entry points in a throwaway local subdirectory."""
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        module = Path(tmp) / 'bounds.so'
        flags = ['-dynamiclib'] if sys.platform == 'darwin' else ['-shared', '-fPIC']
        subprocess.run([os.environ.get('CXX', 'c++'), '-O3', '-std=c++17', *flags,
                        str(ROOT / 'surface_261231_1658.cpp'), '-o', str(module)], check=True)
        dll = ct.CDLL(str(module))
        I, P = ct.c_int, ct.c_void_p
        dll.check.argtypes = [I, P, P, I, I, P]
        dll.poly.argtypes = [I, P, P, I, P, I, I, I, P]
        dll.check.restype = dll.poly.restype = None
        return dll


def double_envelopes(small, high):
    """Sufficient two-copy counterexamples. Place small bounding boxes side by side."""
    winner = np.zeros(len(small), dtype=np.int8)
    for j in range(3):
        need = small.copy()
        need[:, j] *= 2
        fits = (np.sort(high, axis=1) > np.sort(need, axis=1) + EPS).all(1)
        winner[fits] = j + 1
    return winner


class Checker:
    def __init__(self, data, solver, variation):
        self.data, self.solver, self.variation = data, solver, variation
        assert 0 <= variation <= .2
        self.small = data.d - variation
        self.core = np.sort((data.raw - variation)*data.ratios, axis=1)[:, ::-1].copy()
        assert self.core.min() > 0

    def examine(self, ids, high):
        """Positive codes exclude any two mixed variants. Negative codes construct two minima."""
        ids = np.asarray(ids, dtype=int)
        high = np.ascontiguousarray(high, dtype=float)
        assert high.shape == (len(ids), 3) and high.min() > 0 and high.max() < 40
        result = -double_envelopes(self.small[ids], high)
        trial = np.flatnonzero(result == 0)
        if not len(trial):
            return result
        core = np.ascontiguousarray(self.core[ids[trial]])
        boxes = np.ascontiguousarray(high[trial])
        a = np.zeros(len(trial), dtype=np.int32)
        self.solver.check(len(a), core.ctypes.data, boxes.ctypes.data, 40000, 27, a.ctypes.data)
        result[trial[a > 0]] = 1
        for k in trial[a <= 0]:
            v, n = self.data.common_polytope(int(ids[k]), self.variation)
            hit = np.zeros(1, dtype=np.int32)
            self.solver.poly(1, high[k].ctypes.data, v.ctypes.data, len(v), n.ctypes.data, len(n),
                             200000, 29, hit.ctypes.data)
            if hit[0] > 0:
                result[k] = 2
        return result


def sides(data, variation, machine, pitch=.1):
    return pitch * np.ceil((data.d[:, :2] + variation + machine + WALL + GUARD) / pitch)


def assess(data, checker, nominal, machine=.10):
    margin = nominal - machine - (data.d + checker.variation)
    codes = checker.examine(np.arange(len(nominal)), nominal + machine)
    return margin, codes
