"""Offline validation of repeat timings. No model files, GPU or network needed."""
import argparse
from datetime import datetime
from pathlib import PureWindowsPath
import hashlib
from itertools import groupby
import json
import math
from statistics import median

import check_placement as cp
from verify_archive import ROOT, analysis, check_manifest, check_record, require
import benchmark
import latency
import repeat

SHA = "a37e8805324f9a509ea23b8fbf0c5d285e8b53f0ef3d6e0539a5ecebe257189d"


def validate_order(records):
    previous = None
    for row in records:
        t = datetime.fromisoformat(row["started_utc"]).timestamp()
        wall = row["wall_s"]
        require(math.isfinite(wall) and wall > 0, "Invalid duration")
        require(previous is None or t >= previous - .05, "Overlapping or reordered records")
        previous = t + wall


def compare(pairs):
    """Pairs are (reference, candidate); never divide group medians."""
    require(bool(pairs), "Empty comparison")
    ratios = [a["wall_s"] / b["wall_s"] for a, b in pairs]
    return {
        "ratios": ratios, "median": median(ratios),
        "wins": sum(x > 1 for x in ratios),
        "saved_s": median(a["wall_s"] - b["wall_s"] for a, b in pairs),
        "board_delta_mib": median(b["board_mib"] - a["board_mib"] for a, b in pairs),
    }


def checked_jobs(folder, ids):
    require(set(ids) == {p.parent.name for p in folder.glob("*/run.json")},
            f"Missing or extra runs: {folder}")
    rows = [analysis.read_json(folder / i / "run.json") for i in ids]
    validate_order(rows)
    return rows


def verify_stream(suite, sha):
    folder = ROOT / "raw/repeat-4aaf34b"
    plan = analysis.read_json(folder / "plan.json")
    jobs = repeat.schedule(suite["cases"])
    require(plan["jobs"] == [list(j) for j in jobs] and plan["reference"] == "disk"
            and plan["target_interval_ms"] == 200 and plan["suite_sha256"] == sha
            and plan["cli_sha256"] == cp.CLI_SHA, "Unexpected comparison plan")
    rows = checked_jobs(folder, [j[0] for j in jobs])
    results, pairs = {}, []
    for case_id, chunk in groupby(zip(jobs, rows), key=lambda p: p[0][1]):
        records = []
        digest = None
        for (name, _, mode), row in chunk:
            stream = mode == "stream"
            require(row["case_id"] == case_id and row["prefetch"] is stream, "Incorrect mode")
            digest = digest or row["rgb_sha256"]
            result = cp.verify(folder / name, "mixed" if stream else "disk", suite, digest,
                               case_id, stream)
            records.append(result)
        for i in (0, 2):
            a, b = records[i:i + 2]
            pairs.append((a, b) if a["mode"] == "disk" else (b, a))
        results[case_id] = {"rgb": digest, "runs": records}
    pilot = ROOT / "raw/prefetch-pilot/test"
    cp.verify(pilot, "mixed", suite, results["sign"]["rgb"], "sign", True)
    return {"cases": results, "paired": compare(pairs)}


def verify_latency(suite, sha):
    folder = ROOT / "raw/latency-0d71f96"
    plan = analysis.read_json(folder / "batch.json")
    jobs = list(latency.jobs(suite))
    check_manifest(plan, [job[2] for job in jobs], sha)
    require(plan["cli_sha256"] == SHA and plan["profiles"] == latency.profiles(suite)
            and plan["warmup"] == "warmup", "Wrong CLI, warmup or configurations")
    jobs.insert(0, (suite["cases"][0], latency.profiles(suite)[1], "warmup"))
    rows = checked_jobs(folder, [job[2] for job in jobs])
    require(benchmark.summarize(rows[1:]) == analysis.read_json(folder / "summary.json"),
            "Incorrect initial summary")
    retry = ROOT / "raw/latency-retry-0d71f96"
    failed = [r["id"] for r in rows if r["error"]]
    require(failed == ["r01-landscape-baseline"], "Unexpected failures")
    retry_plan = analysis.read_json(retry / "batch.json")
    check_manifest(retry_plan, failed, sha)
    require(retry_plan["cli_sha256"] == SHA, "Retry used another CLI")
    retries = checked_jobs(retry, failed)
    validate_order(rows + retries)
    groups, digests, successes = {}, {}, []
    for (case, cfg, key), row in zip(jobs, rows):
        path = folder / key
        check_record(benchmark, path, suite, case, cfg)
        if key in failed:
            require(not row["image_sha256"] and row["exit_code"] == 1, "Not a failed run")
            path = retry / key
            row = retries[failed.index(key)]
            check_record(benchmark, path, suite, case, cfg)
        require(not row["error"] and row["exit_code"] == 0, f"Failed: {key}")
        require(hashlib.sha256((path / "image.png").read_bytes()).hexdigest()
                == row["image_sha256"], f"File mismatch: {key}")
        samples = analysis.board_samples(path / "gpu.csv", row["monitor_start_offset_s"], row["wall_s"])
        peak = max(int(s["board_memory_mib"]) for s in samples)
        require(peak == row["board_peak_mib"] and 0 < row["denoise_s"] <= row["wall_s"],
                f"Peak or phase mismatch: {key}")
        if key == "warmup":
            continue
        successes.append(row)
        rgb = cp.rgb(path / "image.png")
        if cfg["id"] != "preview":
            require(rgb == cp.rgb(ROOT / "raw/controlled-20261124" / f"r01-{case['id']}-{cfg['id']}" /
                                  "image.png"), f"Changed pixels across dates: {key}")
        label = case["id"] + "-" + cfg["id"]
        require(digests.setdefault(label, rgb) == rgb, f"Different repeat pixels: {label}")
        group = groups.setdefault((case["id"], key[:3]), {})
        group[cfg["id"]] = dict(id=key, wall_s=row["wall_s"], denoise_s=row["denoise_s"],
                                 board_mib=peak)
    require(len(groups) == 6 and all(len(g) == 3 for g in groups.values()), "Incomplete pairs")
    summary = benchmark.summarize(successes)
    result = {"replaced_after_failure": failed, "profiles": summary,
              "groups": list(groups.values()), "rgb": digests}
    for a, b in [("baseline", "combined"), ("baseline", "preview"), ("combined", "preview")]:
        result[a + "_to_" + b] = compare([(g[a], g[b]) for g in groups.values()])
    result["complete_rounds_only"] = compare([(g["baseline"], g["preview"])
                                               for g in groups.values()
                                               if g["baseline"]["id"] not in failed])
    return result


def verify_source(suite):
    """Validate the separate source build without pooling it with release timings."""
    folder = ROOT / "raw/source-preview"
    manifest = analysis.read_json(ROOT / "evidence/source-build/manifest.json")
    script = benchmark.SUITE.with_name("build.ps1").read_text("utf-8").encode("utf-8")
    require(hashlib.sha256(script).hexdigest() == manifest["build_script_lf_sha256"],
            "Build script differs from the recorded version")
    require("Vulkan0" in manifest["vulkan"] and "4060" in manifest["vulkan"],
            "Missing source device record")
    deployment = analysis.read_json(folder / "deployment.json")
    require(deployment["success"] and deployment["attempts"] == ["attempt-01-preview"],
            "Unexpected deployment path")
    path = folder / "attempt-01-preview"
    record = analysis.read_json(path / "run.json")
    expected = benchmark.command(record["command"][0], PureWindowsPath(".work/models"),
                                 suite, suite["cases"][1], latency.profiles(suite)[2],
                                 PureWindowsPath("qwen-image-materials/raw/source-preview/"
                                                    "attempt-01-preview/image.png"), "vulkan0")
    require(record["command"] == expected and record["exit_code"] == 0 and not record["error"],
            "Unexpected source preview command")
    log = (path / "engine.log").read_text("utf-8", errors="replace")
    require("Vulkan0" in log and "1/1 images saved" in log, "Incomplete source run")
    require(record["wall_s"] == manifest["wall_s"] == deployment["total_inference_wall_s"]
            and all(record[k] == v for k, v in benchmark.phase_times(log).items()),
            "Incorrect source timings")
    samples = analysis.board_samples(path / "gpu.csv", record["monitor_start_offset_s"],
                                     record["wall_s"])
    require(samples and max(int(p["board_memory_mib"]) for p in samples) ==
            record["board_peak_mib"] == manifest["board_mib"], "Source telemetry mismatch")
    require(record["image_sha256"] == manifest["file_sha256"] ==
            hashlib.sha256((path / "image.png").read_bytes()).hexdigest(), "Source PNG mismatch")
    require(cp.rgb(path / "image.png") == manifest["rgb_sha256"]
            and cp.rgb(ROOT / "raw/latency-0d71f96/r01-sign-preview/image.png") ==
            manifest["reference_rgb_sha256"], "Source or reference pixels changed")
    print("source preview OK, measured independently of release runs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate published JSON")
    parser.add_argument("--stream-only", action="store_true")
    args = parser.parse_args()
    suite = analysis.read_json(benchmark.SUITE)
    sha = hashlib.sha256(benchmark.SUITE.read_bytes()).hexdigest()
    for key, audit in [("stream", verify_stream), ("latency", verify_latency)]:
        data = audit(suite, sha)
        output = ROOT / "analysis" / (key + ".json")
        if args.write:
            benchmark.write_json(output, data)
        require(analysis.read_json(output) == data, f"Drift in {output.name}")
        print(key, "OK", data.get("paired", data.get("baseline_to_preview")))
        if args.stream_only:
            return
    verify_source(suite)


if __name__ == "__main__":
    main()
