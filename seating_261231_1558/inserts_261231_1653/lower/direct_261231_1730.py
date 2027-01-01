"""Independent 24-box verification by proper rotations and exhaustive graph coloring."""
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / "library"))
from catalog_261231_1610 import Catalog


def incompatibilities(data):
    library = Catalog(extended=True)
    vertices = {i: library.vertices(i).astype(float)[:, [2, 0, 1]] for i in data["ids"]}
    span = {i: np.sort(np.ptp(p, axis=0))[::-1] for i, p in vertices.items()}
    neighbors = {i: set() for i in vertices}
    gaps = []
    for i, j, k, q, n in data["pairs"]:
        assert i < j and k in (i, j) and j not in neighbors[i]
        sizes = np.maximum(span[i], span[j]) + .5
        direction = np.array(n) / np.linalg.norm(n)
        rotation = Rotation.from_quat(q).as_matrix()
        assert abs(np.linalg.det(rotation) - 1) < 1e-12

        def place(points, side):
            center = (points.min(0) + points.max(0)) / 2
            half_travel = (sizes - np.ptp(points, axis=0)) / 2 - 1e-6
            moved = points - center + side * np.where(direction >= 0, 1, -1) * half_travel
            assert np.min(sizes / 2 - abs(moved)) > .999e-6
            return moved

        a = place(vertices[k] @ rotation, -1)
        b = place(vertices[k] @ np.diag([-1, -1, 1]) @ rotation, 1)
        gap = np.min(b @ direction) - np.max(a @ direction)
        assert gap > 0
        gaps.append(gap)
        neighbors[i].add(j)
        neighbors[j].add(i)
    print(len(gaps), "pairs checked, minimum projected separation", min(gaps), "mm")
    return neighbors


class ColorCheck:
    def __init__(self, graph, clique):
        assert len(set(clique)) == len(clique) == 22
        assert all(i in graph[j] for i, j in combinations(clique, 2))
        self.neighbors = graph
        # Renaming inserts puts these mutually incompatible rows in slots 0 through 21.
        self.assignment = {i: slot for slot, i in enumerate(clique)}
        self.visited = 0

    def feasible(self, remaining):
        self.visited += 1
        if not remaining:
            return True
        score = (24, 0)
        for i in remaining:
            occupied = {self.assignment[j] for j in self.neighbors[i] if j in self.assignment}
            free = set(range(23)) - occupied
            if not free:
                return False
            priority = (len(free), -len(self.neighbors[i]))
            if priority < score:
                row, choices, score = i, free, priority
        for slot in choices:
            self.assignment[row] = slot
            if self.feasible(remaining - {row}):
                return True
            del self.assignment[row]
        return False


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Do not disable assertions")
    path = HERE / "bounds_261231_1727" / "fixed_bound_24_261231_1729.json"
    data = json.loads(path.read_text())
    assert data["axis_adjustable"] is False
    problem = ColorCheck(incompatibilities(data), data["initial_clique"])
    assert not problem.feasible(set(data["ids"]) - set(problem.assignment))
    print("Ruled out 23 inserts by checking", problem.visited, "partial assignments.")
