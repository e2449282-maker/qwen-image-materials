"""Verify the frozen Windows placement experiments and regenerate their tables."""

import csv
import hashlib
import json
from pathlib import Path, PureWindowsPath
from statistics import median
import sys

from PIL import Image

from verify_archive import ROOT, analysis, require

sys.path.insert(0, str(ROOT.parent / "qwen-image-core/benchmarks/qwen_image"))
import benchmark
from placement import placement_command

BATCHES = [
    ("placement-4aaf34b", "cpu", "disk"),
    ("mixed-4aaf34b", "mixed", "disk"),
    ("mixed-vs-cpu-4aaf34b", "mixed", "cpu"),
]
CLI_SHA = "c13dfafa22c70f69a94744439c2fb90090de9f800f4511631585c61c01492f16"


def read_samples(path, count, wall):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    times = [float(row["elapsed_s"]) for row in rows]
    require(len(rows) == count and count > 0 and 0 <= times[0] and times[-1] <= wall + .0001
            and all(a < b for a, b in zip(times, times[1:])), f"Invalid sampling window: {path}")
    return rows


def rgb(path):
    require(benchmark.image_dimensions(path) == (384, 384), f"Unexpected PNG size: {path}")
    with Image.open(path) as im:
        return hashlib.sha256(im.convert("RGB").tobytes()).hexdigest()


def verify(folder, mode, suite, digest, case_id="still-life", prefetch=False):
    row = analysis.read_json(folder / "run.json")
    require(row["placement"] == mode and row["exit_code"] == 0 and not row["error"],
            f"Failed or mislabeled run: {folder}")
    argv = row["command"]
    target = PureWindowsPath("qwen-image-materials/raw", folder.parent.name, folder.name, "image.png")
    expected = placement_command(argv[0], PureWindowsPath(".work/models"), suite, target,
                                 mode, case_id, prefetch)
    require(argv == expected and PureWindowsPath(argv[0]).name == "sd-cli.exe",
            f"Changed workload: {folder}")
    log = (folder / "engine.log").read_text(encoding="utf-8", errors="replace")
    require("commit 4aaf34b" in log and "Vulkan0" in log, f"Unexpected backend: {folder}")
    if prefetch:
        require("model prefetch: queued" in log, f"No prefetch event: {folder}")
    phases = benchmark.phase_times(log)
    require(all(v is not None and row[k] == v for k, v in phases.items()),
            f"Timing mismatch: {folder}")
    require(digest == row["rgb_sha256"] == rgb(folder / "image.png"), f"RGB mismatch: {folder}")
    wall = row["wall_s"]
    host = read_samples(folder / "host.csv", row["host_samples"], wall)
    gpu = read_samples(folder / "gpu.csv", row["gpu_samples"], wall)
    for field, key, points in [("working_set_bytes", "peak_working_set_bytes", host),
                               ("private_bytes", "peak_private_bytes", host),
                               ("board_mib", "peak_board_mib", gpu)]:
        peak = max(int(point[field]) for point in points)
        require(peak > 0 and peak == row[key], f"{key} mismatch: {folder}")
    return dict(id=folder.name, mode=mode, wall_s=wall, sample_s=phases["denoise_s"],
                working_mib=row["peak_working_set_bytes"] / 2**20,
                private_mib=row["peak_private_bytes"] / 2**20, board_mib=row["peak_board_mib"],
                host_n=len(host), gpu_n=len(gpu))


def compare(rows):
    require(len(rows) == 4 and rows[0]["mode"] == rows[3]["mode"]
            and rows[1]["mode"] == rows[2]["mode"] != rows[0]["mode"], "Expected ABBA")
    pairs = [(rows[0], rows[1]), (rows[3], rows[2])]
    times = [b["wall_s"] / a["wall_s"] for a, b in pairs]
    return {"speedups": times, "median_speedup": median(times),
            "wall_s_saved": median(b["wall_s"] - a["wall_s"] for a, b in pairs),
            "sample_s_saved": median(b["sample_s"] - a["sample_s"] for a, b in pairs),
            "working_delta_mib": median(a["working_mib"] - b["working_mib"] for a, b in pairs),
            "board_delta_mib": median(a["board_mib"] - b["board_mib"] for a, b in pairs)}


def audit():
    suite = analysis.read_json(benchmark.SUITE)
    digest = rgb(ROOT / "raw/upstream-4aaf34b/dgl.png")
    data = {"rgb_sha256": digest, "batches": {}}
    for name, a, b in BATCHES:
        folder = ROOT / "raw" / name
        plan = analysis.read_json(folder / "plan.json")
        order = [a, b, b, a]
        require(plan["order"] == order and plan["target_interval_ms"] == 200
                and plan["suite_sha256"] == hashlib.sha256(benchmark.SUITE.read_bytes()).hexdigest()
                and plan["cli_sha256"] == CLI_SHA, f"Plan mismatch: {folder}")
        ids = [f"{i:02d}-{mode}" for i, mode in enumerate(order, 1)]
        require({p.parent.name for p in folder.glob("*/run.json")} == set(ids), "Missing/extra run")
        rows = [verify(folder / key, mode, suite, digest) for key, mode in zip(ids, order)]
        data["batches"][name] = {"runs": rows, **compare(rows)}
    dgl = ROOT / "raw/dgl-mixed-4aaf34b"
    require(rgb(dgl / "image.png") == digest, "DGL RGB mismatch")
    require("DGL execution completed" in (dgl / "engine.log").read_text(encoding="utf-8"),
            "DGL run incomplete")
    return data


if __name__ == "__main__":
    results = audit()
    for name, batch in results["batches"].items():
        print(name, "speedup %.3fx, working set delta %+.1f MiB" %
              (batch["median_speedup"], batch["working_delta_mib"]))
    print("12 CLI outputs and the mixed DGL output match the disk DGL reference.")
    target = ROOT / "analysis/placement.json"
    if sys.argv[1:] == ["--write"]:
        target.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    else:
        require(results == analysis.read_json(target), "Archive differs from recomputed results")
        print("Published placement.json verified.")
