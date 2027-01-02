"""Capture Pico output safely, or decode an archived raw stream. No motion commands."""

from pathlib import Path
from datetime import datetime
from statistics import median
import argparse, binascii, csv, json, re, subprocess, sys

HERE = Path(__file__).resolve().parent
BOARD = HERE / "passive_270101_1621.py"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def acquire(port, path):
    require(
        port.startswith("/dev/") or re.fullmatch("COM[0-9]+", port),
        "Choose one explicit serial port",
    )
    cmd = [sys.executable, "-u", "-m", "mpremote", "connect", port, "run", str(BOARD)]
    with path.open("xb") as raw, subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for line in proc.stdout:
            raw.write(line)
            if line.strip() == b"READY":
                print(
                    "Capture started. Keep clear for 3 seconds. Add the blanks between seconds 3 and 6. Leave untouched through second 10.",
                    flush=True,
                )
        require(
            proc.wait() == 0,
            "mpremote failed. Keep the raw evidence and check board messages.",
        )


def pulses(samples, mask):
    spans = []
    start = None
    for i, v in enumerate(samples):
        if v & mask and start is None:
            start = i
        if not v & mask and start is not None:
            spans.append([start / 2, (i - start) / 2])
            start = None
    require(start is None, "Beam remained dark at end")
    return spans


def decode(raw):
    lines = raw.decode("ascii").splitlines()
    require(
        len(lines) > 2503 and lines[0] == "READY",
        "Missing capture header or incomplete stream",
    )
    require(
        lines[1] == "PICO1,500,8,2500,HIGH,25",
        "Unknown format, polarity, or sample interval",
    )
    crc = binascii.crc32(("\n".join(lines[1:-1]) + "\n").encode("ascii")) & 0xFFFFFFFF
    require(lines[-1] == "CRC,%08x" % crc, "Checksum mismatch or missing footer")
    key, n, flags, elapsed = lines[-2].split(",")
    n = int(n)
    require(
        key == "STATUS" and int(flags) == 0,
        "Acquisition queue stalled or missing status",
    )
    require(9999300 <= int(elapsed) <= 10002000, "Acquisition time out of bounds")
    require(
        90 <= n <= 920 and len(lines) == 2504 + n, "Missing or unexpected sample count"
    )
    words = []
    adc = []
    samples = []
    for kind, count, start, rows in [("B", 2500, 2, words), ("W", n, 2502, adc)]:
        for j in range(count):
            tag, idx, stamp, value = lines[start + j].split(",")
            stamp, value = int(stamp), int(value)
            require(tag == kind and int(idx) == j, "Record sequence changed")
            require(
                0 <= stamp <= int(elapsed) and (not j or stamp > rows[-1][0]),
                "Invalid timestamp",
            )
            if kind == "B":
                require(
                    0 <= value < 65536 and -200 <= (stamp - 3500 - j * 4000) <= 2000,
                    "Timing or mask error",
                )
                samples.extend((value >> s) & 3 for s in range(14, -1, -2))
            else:
                require(0 <= value < 2**24, "Invalid raw counts")
                value = value - 2**24 if value >= 2**23 else value
                require(-8388608 < value < 8388607, "Scale at full range")
            rows.append((stamp, value))
    return samples, adc


def analyze(raw, known):
    samples, adc = decode(raw)
    faults = []
    if any(samples[:6000] + samples[16000:]):
        faults.append("Beam blocked during reference period")
    traces = {k: pulses(samples, v) for k, v in [("A", 1), ("B", 2), ("union", 3)]}
    for key, events in traces.items():
        if len(events) != known:
            faults.append(key + " pulse count differs from known input")
    gaps = [b[0] - a[0] for a, b in zip(adc, adc[1:])]
    typical = median(gaps)
    if not (9500 <= typical <= 15500 or 80000 <= typical <= 120000):
        faults.append("Unusual scale rate")
    if min(gaps) < 0.6 * typical or max(gaps) > 1.5 * typical:
        faults.append("Irregular scale timing")
    if adc[0][0] > typical or 10000000 - adc[-1][0] > 1.5 * typical:
        faults.append("Scale coverage incomplete")
    if len({v for _, v in adc}) == 1:
        faults.append("Frozen scale signal")
    stats = {}
    for key, start in [("empty", 1), ("after", 8)]:
        a = [v for t, v in adc if start * 1000000 <= t < (start + 2) * 1000000]
        require(len(a) >= 12, "Insufficient weight window")
        stats[key] = dict(
            n=len(a),
            median=median(a),
            span=max(a) - min(a),
            drift=median(a[len(a) // 2 :]) - median(a[: len(a) // 2]),
        )
    delta = stats["after"]["median"] - stats["empty"]["median"]
    return (
        dict(
            known_input=known,
            pulses_ms_start_width=traces,
            scale_counts=stats,
            delta_counts=delta,
            median_scale_hz=round(1e6 / typical, 3),
            warnings=faults,
        ),
        samples,
        adc,
    )


def save(folder, stamp, summary, beams, weight):
    with (folder / f"beams_{stamp}.csv").open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(["nominal_us", "A_blocked", "B_blocked"])
        w.writerows((i * 500, v & 1, (v >> 1) & 1) for i, v in enumerate(beams))
    with (folder / f"scale_{stamp}.csv").open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(["retrieval_us", "counts"])
        w.writerows(weight)
    with (folder / f"measures_{stamp}.json").open("x") as f:
        json.dump(summary, f, indent=2)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--port")
    mode.add_argument("--replay", type=Path)
    p.add_argument(
        "--known",
        required=True,
        type=int,
        choices=[0, 1, 2, 3, 4, 5],
        help="Known blank input count",
    )
    p.add_argument(
        "--tag",
        required=True,
        help="Short label using lowercase letters, digits, and underscores",
    )
    args = p.parse_args()
    require(re.fullmatch("[a-z][a-z0-9_]{0,42}", args.tag), "Invalid trial label")
    stamp = datetime.now().strftime("%y%m%d_%H%M")
    folder = Path.cwd() / f"{args.tag}_{stamp}"
    folder.mkdir(exist_ok=False)
    path = folder / f"raw_{stamp}.txt"
    print("Trial folder", folder.name, flush=True)
    if args.port:
        acquire(args.port, path)
    else:
        with path.open("xb") as f:
            f.write(args.replay.read_bytes())
    result = analyze(path.read_bytes(), args.known)
    save(folder, stamp, *result)
    print(json.dumps(result[0], indent=2))
    print(
        "Raw measurements only. Check the physical count, cup position, and settling separately."
    )


if __name__ == "__main__":
    main()
