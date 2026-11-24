"""Verify a completed benchmark batch and calculate its paired summaries."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from PIL import Image, ImageChops, ImageStat


CONFIGS = ("baseline", "steps", "quant", "combined", "memory")
COMPARISONS = {
    "steps_at_q3": ("baseline", "steps"),
    "steps_at_q2": ("quant", "combined"),
    "quant_at_20": ("baseline", "quant"),
    "quant_at_8": ("steps", "combined"),
    "budget_at_q2_8": ("combined", "memory"),
    "combined_vs_baseline": ("baseline", "combined"),
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify_output(folder, row):
    image = folder / "image.png"
    if row["exit_code"] != 0 or row["error"] or not row["image_sha256"]:
        return False
    if sha256(image.read_bytes()).hexdigest() != row["image_sha256"]:
        raise ValueError(f"PNG SHA-256 differs from the run record at {folder}")
    with Image.open(image) as picture:
        dimensions = picture.size
        picture.verify()
    if dimensions != (row["width"], row["height"]):
        raise ValueError(f"PNG dimensions differ from the run record at {folder}")
    return True


def board_samples(path, start, duration):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        samples = list(csv.DictReader(stream))
    return [row for row in samples if start <= float(row["monitor_seconds"]) <= start + duration]


def load_runs(batch):
    names = read_json(batch / "batch.json")["scheduled_runs"]
    runs = []
    for name in names:
        directory = batch / name
        record = directory / "run.json"
        if not record.is_file():
            continue
        row = read_json(record)
        row["success"] = verify_output(directory, row)
        row["png"] = f"{batch.name}/{name}/image.png" if row["success"] else None
        row["source_batch"] = batch.name
        row["repeat"] = row["id"].split("-", 1)[0]
        row["phase_share_pct"] = 100 * row["denoise_s"] / row["wall_s"] if row["denoise_s"] else None
        row["sampled_peak_minus_idle_mib"] = (
            row["board_peak_mib"] - row["board_idle_mib"]
            if row["board_peak_mib"] is not None and row["board_idle_mib"] is not None else None
        )
        samples = board_samples(directory / "gpu.csv", row["monitor_start_offset_s"], row["wall_s"])
        row["gpu_util_sample_median_pct"] = median(int(sample["gpu_util_percent"]) for sample in samples) if samples else None
        row["gpu_util_sample_max_pct"] = max((int(sample["gpu_util_percent"]) for sample in samples), default=None)
        row["gpu_temp_max_c"] = max((int(sample["temperature_c"]) for sample in samples), default=None)
        if samples:
            measured_peak = max(int(sample["board_memory_mib"]) for sample in samples)
            if abs(len(samples) - row["gpu_samples_during_run"]) > 1 or measured_peak != row["board_peak_mib"]:
                raise ValueError(f"GPU sample window disagrees with {name}")
        runs.append(row)
    return names, runs


def med(rows, field):
    points = [row[field] for row in rows if row.get(field) is not None]
    return median(points) if points else None


def summary(runs):
    report = {}
    for config in CONFIGS:
        group = [row for row in runs if row["config"] == config]
        valid = [row for row in group if row["success"]]
        times = [row["wall_s"] for row in valid]
        report[config] = {
            "valid": len(valid),
            "recorded": len(group),
            "wall_median_s": med(valid, "wall_s"),
            "wall_min_s": min(times, default=None),
            "wall_max_s": max(times, default=None),
            "condition_median_s": med(valid, "conditioning_s"),
            "denoise_median_s": med(valid, "denoise_s"),
            "decode_median_s": med(valid, "decode_s"),
            "sample_share_median_pct": med(valid, "phase_share_pct"),
            "board_peak_median_mib": med(valid, "board_peak_mib"),
            "sampled_peak_minus_idle_median_mib": med(valid, "sampled_peak_minus_idle_mib"),
            "images_per_min": 60 * len(times) / sum(times) if times else None,
        }
    return report


def compare_images(left, right):
    with Image.open(left) as p, Image.open(right) as q:
        diff = ImageChops.difference(p.convert("RGB"), q.convert("RGB"))
        return sum(ImageStat.Stat(diff).mean) / 3, max(high for _, high in diff.getextrema())


def paired(runs, raw):
    valid = {(row["case"], row["repeat"], row["config"]): row for row in runs if row["success"]}
    pairs = {}
    for identifier, (before, after) in COMPARISONS.items():
        comparison = []
        for case, rep, config in valid:
            if config != before or (case, rep, after) not in valid:
                continue
            a, b = valid[case, rep, before], valid[case, rep, after]
            peak = (b["board_peak_mib"] - a["board_peak_mib"]
                    if a["board_peak_mib"] is not None and b["board_peak_mib"] is not None else None)
            mae, pixel_max = compare_images(raw / a["png"], raw / b["png"])
            comparison.append({
                "case": case, "repeat": rep, "before": before, "after": after,
                "before_wall_s": a["wall_s"], "after_wall_s": b["wall_s"],
                "is_retry_pair": a["is_retry"] or b["is_retry"],
                "speedup": a["wall_s"] / b["wall_s"], "wall_delta_s": b["wall_s"] - a["wall_s"],
                "board_peak_delta_mib": peak, "image_mae": mae, "image_max_diff": pixel_max,
            })
        pairs[identifier] = {
            "before": before, "after": after, "n_pairs": len(comparison),
            "speedup_median": med(comparison, "speedup"),
            "board_peak_delta_median_mib": med(comparison, "board_peak_delta_mib"),
            "rows": comparison,
        }
    return pairs


def normalize_command(command):
    command = command.copy()
    command[command.index("--output") + 1] = "<output>"
    return command


def merge_retries(batch, initial, retries):
    initial_runs = {row["id"]:row for row in initial}
    valid = {row["id"] for row in initial if row["success"]}
    merged = [{**row, "is_retry":False} for row in initial]
    for retry in retries:
        if retry.parent.resolve() != batch.parent.resolve():
            raise ValueError("Retry and initial batch must be siblings")
        _, rows = load_runs(retry)
        for row in rows:
            key = row["id"]
            if key not in initial_runs or key in valid:
                raise ValueError(f"Only a failed original run may be retried: {key}")
            prior = initial_runs[key]
            if normalize_command(prior["command"]) != normalize_command(row["command"]):
                raise ValueError(f"Retry uses different inference parameters: {key}")
            if row["success"]:
                valid.add(key)
            merged.append({**row, "is_retry":True})
    return merged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--retry", type=Path, action="append", default=[])
    parser.add_argument("--allow-incomplete", action="store_true")
    args = parser.parse_args()
    names, initial = load_runs(args.batch)
    if len(initial) != len(names) and not args.allow_incomplete:
        parser.error(f"Only {len(initial)}/{len(names)} runs have final records")
    records = merge_retries(args.batch, initial, args.retry)
    args.output.mkdir(parents=True, exist_ok=True)
    results = {
        "batch": args.batch.name, "scheduled": len(names), "recorded": len(initial),
        "attempts": len(records), "initial_success": sum(row["success"] for row in initial),
        "success": sum(row["success"] for row in records),
        "runs": [{key: value for key, value in row.items() if key != "command"} for row in records],
        "configs": summary(records), "pairs": paired(records, args.batch.parent),
    }
    (args.output / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    if records:
        fields = list(results["runs"][0])
        with (args.output / "runs.csv").open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(results["runs"])
    print(f"{results['success']}/{results['scheduled']} runs produced verified PNGs")


if __name__ == "__main__":
    main()
