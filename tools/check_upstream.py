"""Recompute the separate DGL and legacy CLI smoke comparison on 4aaf34b."""

import hashlib
from pathlib import Path
import sys

from PIL import Image

from verify_archive import ROOT, analysis, require

sys.path.insert(0, str(ROOT.parent / "qwen-image-core/benchmarks/qwen_image"))
import benchmark


def pixels(path):
    require(benchmark.image_dimensions(path) == (384, 384), f"Invalid dimensions: {path}")
    with Image.open(path) as image:
        return image.convert("RGB").tobytes()


def main():
    root = ROOT / "raw/upstream-4aaf34b"
    reference = pixels(root / "dgl.png")
    print("RGB SHA-256:", hashlib.sha256(reference).hexdigest())
    print("DGL", benchmark.phase_times((root / "dgl.log").read_text(encoding="utf-8")))
    rows = []
    for directory, config in [("cli", "memory"), ("cli-5g", "combined")]:
        batch = root / directory
        _, runs = analysis.load_runs(batch)
        require(len(runs) == 1 and runs[0]["success"], f"Missing successful run in {batch}")
        row = runs[0]
        require(row["config"] == config and row["gpu_samples_during_run"] > 0,
                f"Unexpected profile or empty monitoring window in {batch}")
        folder = batch / row["id"]
        log = (folder / "engine.log").read_text(encoding="utf-8")
        require("commit 4aaf34b" in log and "Vulkan0" in log, "Unexpected engine/device")
        require(pixels(folder / "image.png") == reference, "Different RGB output")
        phases = benchmark.phase_times(log)
        require(all(x is not None for x in phases.values()), "Missing executor timings")
        print(config, row["wall_s"], "s", row["board_peak_mib"], "MiB", phases)
        rows.append(row)
    before, after = rows
    args = analysis.normalize_command(before["command"])
    args[args.index("--max-vram") + 1] = "5"
    require(before["max_vram_gib"] == 3.5 and args == analysis.normalize_command(after["command"]),
            "Unexpected change beyond budget and output path")
    print("Identical RGB across all three images")
    print("CLI wall ratio %.3fx, peak delta %+d MiB" % (
        before["wall_s"] / after["wall_s"], after["board_peak_mib"] - before["board_peak_mib"]))


if __name__ == "__main__":
    main()
