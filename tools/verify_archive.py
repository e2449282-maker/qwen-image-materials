"""Audit the published paired experiment using only local files, Python and Pillow."""

import argparse
import csv
import hashlib
import importlib.util
from pathlib import Path, PureWindowsPath
import subprocess
import sys
import tempfile

import analyze_experiment as analysis

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "raw" / "controlled-20261124"
RETRY = ROOT / "raw" / "controlled-retry-20261124"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_manifest(meta, jobs, digest):
    require(meta["suite_sha256"] == digest, "workloads.json fingerprint mismatch")
    require(meta["backend"] == "vulkan0" and meta["monitor_interval_ms"] == 200,
            "Unexpected backend or monitoring interval")
    require(meta["scheduled_runs"] == list(jobs), "Missing, duplicated or reordered jobs")


def check_record(bench, folder, suite, case, config):
    row = analysis.read_json(folder / "run.json")
    expected = dict(id=folder.name, case=case["id"], seed=case["seed"], config=config["id"],
                    width=suite["width"], height=suite["height"], steps=config["steps"],
                    weight=config["weight"], max_vram_gib=config["max_vram"])
    for key, value in expected.items():
        require(row[key] == value, f"{folder.name}: wrong {key}")
    argv = row["command"]
    require(PureWindowsPath(argv[0]).name == "sd-cli.exe", f"{folder.name}: unexpected CLI")
    output = PureWindowsPath("qwen-image-materials", "raw", folder.parent.name, folder.name, "image.png")
    command = bench.command(argv[0], PureWindowsPath(".work/models"), suite, case, config,
                            output, "vulkan0")
    require(command == argv, f"{folder.name}: command differs from workload")
    log = (folder / "engine.log").read_text(encoding="utf-8", errors="replace")
    require("commit 0d71f96" in log and "Vulkan0" in log, f"{folder.name}: unexpected engine/device")
    for key, value in bench.phase_times(log).items():
        require(row[key] == value, f"{folder.name}: log disagrees with {key}")
    samples = analysis.board_samples(folder / "gpu.csv", row["monitor_start_offset_s"], row["wall_s"])
    require(samples and abs(len(samples) - row["gpu_samples_during_run"]) <= 1,
            f"{folder.name}: missing or inconsistent GPU samples")
    if row["exit_code"] == 0:
        require(bench.image_dimensions(folder / "image.png") == (suite["width"], suite["height"]),
                f"{folder.name}: invalid PNG dimensions")
    else:
        require(row["exit_code"] == 1 and "RAM graph capacity exceeded" in log
                and row["error"] and not row["image_sha256"], f"{folder.name}: unexplained failure")


def audit(core):
    path = core / "benchmarks" / "qwen_image" / "benchmark.py"
    spec = importlib.util.spec_from_file_location("course_benchmark", path)
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    suite = analysis.read_json(bench.SUITE)
    digest = hashlib.sha256(bench.SUITE.read_bytes()).hexdigest()
    jobs = {key: (case, config) for case, config, key in bench.schedule(suite, None, None, 1)}
    require(len(jobs) == 15, "Expected three scenes and five profiles")
    retry_id = "r01-landscape-memory"
    for batch, plan in [(BATCH, jobs), (RETRY, {retry_id: jobs[retry_id]})]:
        check_manifest(analysis.read_json(batch / "batch.json"), plan, digest)
        require({p.parent.name for p in batch.glob("*/run.json")} == set(plan),
                f"{batch.name}: unexpected record set")
        for key, (case, config) in plan.items():
            check_record(bench, batch / key, suite, case, config)
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run([sys.executable, str(Path(analysis.__file__)), str(BATCH), temp,
                        "--retry", str(RETRY)], check=True)
        results = analysis.read_json(Path(temp) / "summary.json")
        require(results == analysis.read_json(ROOT / "analysis" / "summary.json"),
                "Recomputed summary differs from archive")
        require((results["attempts"], results["initial_success"], results["success"]) == (16, 14, 15),
                "Unexpected success or retry counts")
        for directory in [Path(temp), ROOT / "analysis"]:
            with (directory / "runs.csv").open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            require(rows == [{k: "" if v is None else str(v) for k, v in run.items()}
                             for run in results["runs"]], "CSV differs from summary")
    print("PASS: 16 attempts, 14 initial successes, 1 matched retry, 15 verified images.")
    print("Workloads, arguments, engine phases, GPU windows, summary.json and runs.csv agree.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, default=ROOT.parent / "qwen-image-core")
    try:
        audit(parser.parse_args().core)
    except (OSError, KeyError, IndexError, ValueError, SyntaxError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Audit failed: {exc}")
