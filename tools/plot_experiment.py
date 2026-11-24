"""Render the performance plots from the verified local records."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt


IDS = ["baseline", "steps", "quant", "combined", "memory"]
LABELS = ["B 基线", "S 减步", "Q 量化", "SQ 组合", "M 低预算"]
CASE_LABELS = {"still-life": "静物", "sign": "店招", "landscape": "风景"}
COLORS = ["#335a73", "#4684a0", "#7163a2", "#007f74", "#c27b32"]
INK = "#182b3a"


def tune_fonts():
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        font_manager.fontManager.addfont(font)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams.update({
        "axes.unicode_minus": False, "font.size": 12, "text.color": INK,
        "axes.labelcolor": INK, "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#a5b3bd", "grid.color": "#dfe6eb", "savefig.facecolor": "white",
    })


def save(fig, output, name):
    fig.savefig(output / (name + ".png"), dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def latency(summary, output):
    rows = [r for r in summary["runs"] if r["success"]]
    cases = list(CASE_LABELS)
    fig, ax = plt.subplots(figsize=(9.2, 4.25), constrained_layout=True)
    offsets = [-.34, -.17, 0, .17, .34]
    for i, (config, label, color) in enumerate(zip(IDS, LABELS, COLORS)):
        for c, case in enumerate(cases):
            values = [r["wall_s"] for r in rows if r["case"] == case and r["config"] == config]
            if values:
                height = median(values)
                ax.bar(c + offsets[i], height, width=.155, color=color, zorder=3,
                       label=label if c == 0 else None)
                ax.text(c + offsets[i], height + 2, f"{height:.0f}", ha="center", va="bottom", fontsize=8.4)
    ax.set_ylabel("端到端耗时（秒/图）")
    ax.set_xticks(range(len(cases)), [CASE_LABELS[key] for key in cases])
    ax.grid(axis="y", zorder=0)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.10)
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(.5, -.14), frameon=False)
    save(fig, output, "latency-by-case")


def memory(summary, output):
    rows = [r for r in summary["runs"] if r["success"]]
    fig, ax = plt.subplots(figsize=(8.8, 4.25), constrained_layout=True)
    for i, (config, label, color) in enumerate(zip(IDS, LABELS, COLORS)):
        points = [r["board_peak_mib"] for r in rows if r["config"] == config and r["board_peak_mib"] is not None]
        if points:
            value = median(points)
            ax.bar(i, value, color=color, width=.64, alpha=.91, zorder=2)
            ax.scatter([i] * len(points), points, s=26, color="#162b39", edgecolors="white", linewidths=.5, zorder=4)
            ax.text(i, max(points)+105, f"{value:.0f}", ha="center", fontsize=10)
    ax.axhline(8188, color="#456778", linestyle="--", linewidth=1.15, label="nvidia-smi 报告容量 8188 MiB")
    ax.grid(axis="y", zorder=0)
    ax.set_ylim(0, 9200)
    ax.set_ylabel("整卡显存采样峰值（MiB）")
    ax.set_xticks(range(len(IDS)), LABELS)
    ax.legend(loc="lower center", frameon=False)
    save(fig, output, "vram-by-config")


def phases(summary, output):
    rows = [r for r in summary["runs"] if r["success"] and r["denoise_s"] is not None]
    fig, ax = plt.subplots(figsize=(9, 3.7), constrained_layout=True)
    for i, config in enumerate(IDS):
        points = [r for r in rows if r["config"] == config
                  and r["conditioning_s"] is not None and r["decode_s"] is not None]
        if not points:
            continue
        ordered = sorted(points, key=lambda r: r["wall_s"])
        row = ordered[len(ordered)//2]
        named = [row["conditioning_s"], row["denoise_s"], row["decode_s"]]
        times = named + [max(0, row["wall_s"]-sum(named))]
        fixed = ["#8ec1cf", "#214d6a", "#e9a450", "#d0dce3"]
        left = 0
        for idx, (time, col) in enumerate(zip(times, fixed)):
            ax.barh(i, time, left=left, color=col, height=.56, zorder=3,
                    label=["文本条件", "去噪采样", "VAE 解码", "其余时间"][idx] if i == 0 else None)
            left += time
        ax.text(left + 3, i, f"{left:.1f}", va="center", fontsize=9)
    ax.set_yticks(range(len(IDS)), LABELS)
    ax.set_xlabel("秒")
    ax.invert_yaxis()
    ax.grid(axis="x", zorder=0)
    ax.set_xlim(0, ax.get_xlim()[1] * 1.12)
    ax.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.18))
    save(fig, output, "phase-breakdown")


def gpu_trace(summary, raw, output):
    candidates = [r for r in summary["runs"] if r["success"] and r["config"] == "combined"]
    if not candidates:
        return
    row = candidates[0]
    source = raw / row["source_batch"] / row["id"] / "gpu.csv"
    with source.open(newline="", encoding="utf-8-sig") as stream:
        data = list(csv.DictReader(stream))
    x = [float(sample["monitor_seconds"])-row["monitor_start_offset_s"] for sample in data]
    mem = [int(sample["board_memory_mib"]) for sample in data]
    util = [int(sample["gpu_util_percent"]) for sample in data]
    fig, axes = plt.subplots(2, 1, figsize=(8.9, 4.85), sharex=True, constrained_layout=True)
    for ax, series, label, color, top in zip(
        axes, [mem,util], ["整卡显存（MiB）","GPU 利用率（%）"], ["#007f74","#335a73"], [8188,100]
    ):
        ax.plot(x, series, color=color, linewidth=1)
        ax.set_ylim(0, top*1.04)
        ax.set_ylabel(label)
        ax.grid(axis="y")
    axes[1].set_xlabel("相对 CLI 启动时间（秒）")
    save(fig, output, "live-nvidia-smi")


def wddm_trace(source, output):
    with source.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    selected = [r for r in rows if r["engine"].endswith("engtype_3d")]
    if not selected:
        return
    fig, ax = plt.subplots(figsize=(8.6, 3.1), constrained_layout=True)
    ax.plot(range(len(selected)), [float(r["util_percent"]) for r in selected], color="#1c687d", marker=".", lw=1.5)
    ax.set_ylim(0, 100)
    ax.set_xlabel("进程采样序号（约 1 秒/样本）")
    ax.set_ylabel("3D 引擎利用率（%）")
    ax.grid(axis="y")
    save(fig, output, "wddm-sd-cli")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("analysis", type=Path)
    ap.add_argument("raw", type=Path)
    ap.add_argument("evidence", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    data = json.loads((args.analysis / "summary.json").read_text(encoding="utf-8"))
    tune_fonts()
    latency(data, args.output)
    memory(data, args.output)
    phases(data, args.output)
    gpu_trace(data, args.raw, args.output)
    sources = sorted(args.evidence.glob("wddm-sd-cli-*.csv"))
    if sources:
        wddm_trace(sources[0], args.output)


if __name__ == "__main__":
    main()
