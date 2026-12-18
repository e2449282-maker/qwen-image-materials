"""Produce the data-derived trade-off chart and the inference architecture diagram."""

import argparse
import json
from pathlib import Path

from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from plot_experiment import IDS, LABELS, COLORS, tune_fonts, save


def architecture(output):
    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.set(xlim=(0, 11), ylim=(0, 6))
    ax.axis("off")

    def box(x, y, w, h, label, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08", ec=color, fc="white", lw=1.8))
        ax.text(x+w/2, y+h/2, label, ha="center", va="center", fontsize=12)

    def arrow(x, y, x2, y2, label=""):
        ax.add_patch(FancyArrowPatch((x, y), (x2, y2), arrowstyle="-|>", mutation_scale=16, lw=1.5, color="#335a73"))
        if label:
            ax.text((x+x2)/2, (y+y2)/2+0.13, label, ha="center", fontsize=10)

    box(.3, 4.5, 2.4, .8, "提示词 / 固定 seed", "#335a73")
    box(3.2, 4.5, 2.8, .8, "Qwen2.5-VL 文本编码", "#335a73")
    box(6.6, 4.5, 3.9, .8, "条件向量 / 初始潜变量", "#335a73")
    arrow(2.7, 4.9, 3.2, 4.9)
    arrow(6, 4.9, 6.6, 4.9)
    box(.3, 2.5, 2.4, 1.1, "SSD 上的 GGUF\nQ3_K_S / Q2_K", "#7163a2")
    box(3.25, 2.5, 2.7, 1.1, "CPU 主存缓冲\n分段装载 / 同步", "#7163a2")
    box(6.6, 2.3, 3.9, 1.5, "RTX 4060 / Vulkan0\nDiT 去噪循环 20 / 8 步\n管理预算 5 / 3.5 GiB", "#007f74")
    arrow(2.7, 3.05, 3.25, 3.05)
    arrow(5.95, 3.05, 6.6, 3.05, "PCIe")
    arrow(8.55, 4.5, 8.55, 3.8)
    box(6.6, .55, 3.9, .8, "VAE 解码 → 384×384 PNG", "#007f74")
    arrow(8.55, 2.3, 8.55, 1.35)
    box(.3, .55, 5.65, .8, "日志 / nvidia-smi 200 ms / SHA-256", "#c27b32")
    arrow(6.6, .95, 5.95, .95)
    ax.text(.3, .15, "结构示意：权重分段进出设备缓冲区，计量覆盖完整 CLI 生命周期。", fontsize=11)
    save(fig, output, "architecture")


def tradeoff(summary, output):
    fig, ax = plt.subplots(figsize=(9, 4.6), constrained_layout=True)
    offsets = [(5, 5), (5, 5), (-74, -4), (5, 6), (6, 6)]
    for key, label, color, offset in zip(IDS, LABELS, COLORS, offsets):
        row = summary["configs"][key]
        x, y = row["board_peak_median_mib"], row["wall_median_s"]
        ax.scatter(x, y, color=color, s=110, edgecolor="white", linewidth=1, zorder=3)
        ax.annotate(f"{label}\n{x} MiB, {y:.1f} s", (x, y), xytext=offset, textcoords="offset points", fontsize=10)
    ax.set(xlabel="整卡峰值显存中位数（MiB）", ylabel="端到端耗时中位数（s）", xlim=(4400, 7100), ylim=(60, 350))
    ax.grid(alpha=.7)
    save(fig, output, "latency-memory-tradeoff")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    tune_fonts()
    architecture(args.output)
    tradeoff(json.loads(args.summary.read_text(encoding="utf-8")), args.output)


if __name__ == "__main__":
    main()
