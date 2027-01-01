"""Verify a closed box with one of several fixed depths and two adjustable side spans."""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
import gzip
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from columns_261231_1658 import d, e, lib, raw, sh
from evaluate_261231_1657 import check
from polish_261231_1659 import hullcheck

RESERVE = .50001  # total on each span including a small float32 guard
GRID = .1
WITNESSES = np.array([131, 781, 2945, 1507, 4006])


@dataclass(frozen=True)
class Stops:
    heights: tuple
    depth_error: tuple | float
    side_error: float

    def verify(self):
        heights = np.array(self.heights)
        tol = np.broadcast_to(self.depth_error, heights.shape)
        assert np.all(np.diff(heights - tol) > 0)
        index = np.searchsorted(heights - tol, d[:, 2] + RESERVE)
        assert np.all(index < len(heights)), "Depth range too small"
        sides = GRID * np.ceil((d[:, :2] + RESERVE + self.side_error) / GRID)
        nominal = np.column_stack([sides, heights[index]])
        err = np.column_stack([np.full_like(sides, self.side_error), tol[index]])
        margin = nominal - err - d
        assert np.all(margin >= .50), "Too small for aligned single loading"
        # Monotonicity of containment checks the entire tolerance box via its extremes.
        largest = nominal + err
        assert np.all(largest[:, 2] < 2 * d[:, 2])
        nodes = check(e, largest, 40000, 27)
        fallback = nodes < 0
        for i in np.flatnonzero(fallback):
            nodes[i] = hullcheck(i, largest[i], nodes=200000, depth=29)[0]
        assert np.all(nodes > 0), np.flatnonzero(nodes <= 0)
        print(f"{len(heights)} depths, uses {np.bincount(index).tolist()}, "
              f"ellipsoid {sum(~fallback)}, surface {sum(fallback)}, "
              f"triangles on surface {sum(fallback & (sh == 'triangle'))}")
        print("  nominal min/max", nominal.min(0), nominal.max(0), "min clearance", margin.min(0))
        print("  largest full box", largest.max(0), "depth > width", sum(nominal[:, 2] > nominal[:, 1]))
        return nominal, fallback, nodes


PLANS = (
    Stops((2.14, 3.31, 4.95, 7.50, 11.70), (.02, .005, .025, .05, .05), .04),
    Stops((2.08, 3.0, 4.1, 5.8, 8.2, 11.7), .075, .075),
    Stops((1.9, 2.3, 3.1, 4.0, 5.8, 8.2, 11.7), .10, .10),
)


def validate_inputs():
    measured = np.array([np.ptp(lib.vertices(i).astype(float), axis=0)[[2, 0, 1]]
                         for i in range(len(lib.rows))])
    assert len(measured) == 12684 and np.array_equal(raw, measured)
    assert np.array_equal(d, np.sort(measured, axis=1)[:, ::-1])
    assert np.all(np.isfinite(e)) and np.all(e > 0) and np.all(np.diff(e, axis=1) <= 0)
    h = d[WITNESSES, 2]
    lower, upper = h + .5, 2*h
    assert np.all(upper[:-1] < lower[1:])
    print("Disjoint required depth intervals", np.column_stack([WITNESSES, lower, upper]))
    print("W and H exchanged from catalog axes", sum(raw[:, 1] < raw[:, 2]))


def save(results):
    path = HERE / datetime.now().strftime("settings_%y%m%d_%H%M.csv.gz")
    with gzip.open(path, "xt", newline="") as file:
        writer = csv.writer(file)
        fields = ["row_id", "mesh_id", "shape", "pill_axes_in_box_order"]
        for plan in PLANS:
            fields.extend(f"{name}_{len(plan.heights)}" for name in
                          ("L_mm", "W_mm", "H_mm", "test", "nodes"))
        writer.writerow(fields)
        for i, row in enumerate(lib.rows):
            order = "".join("LWT"[j] for j in np.argsort(-raw[i], kind="stable"))
            values = [i, row["mesh_id"], row["shape"], order]
            for nominal, fallback, nodes in results:
                values += [*(f"{x:.2f}" for x in nominal[i]),
                           "surface" if fallback[i] else "ellipsoid", nodes[i]]
            writer.writerow(values)
    with gzip.open(path, "rt", newline="") as file:
        reader = csv.reader(file)
        assert next(reader) == fields
        rows = list(reader)
        assert len(rows) == len(d)
        for col, (nominal, _, _) in enumerate(results):
            offset = 4 + 5 * col
            assert np.allclose(np.array([r[offset:offset+3] for r in rows], float),
                               nominal, atol=1e-10, rtol=0)
    print("Checked", path, path.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="Write a new timestamped settings table")
    args = parser.parse_args()
    validate_inputs()
    results = [plan.verify() for plan in PLANS]
    if args.save:
        save(results)
