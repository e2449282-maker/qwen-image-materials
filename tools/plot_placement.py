"""Plot each process as a point in the host working set / latency plane."""
from pathlib import Path
import json

from matplotlib import pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = json.loads((ROOT / "analysis/placement.json").read_text("utf-8"))
    names = {item.name for item in font_manager.fontManager.ttflist}
    font = next(n for n in ["SimSun", "Noto Serif CJK SC", "Microsoft YaHei", "PingFang SC"]
                if n in names)
    plt.rcParams["font.family"] = ["Times New Roman" if "Times New Roman" in names else "DejaVu Serif", font]
    fig, ax = plt.subplots(figsize=(7.1, 3.5))
    fig.subplots_adjust(left=.10, right=.96, bottom=.18, top=.84)
    rows = [r for b in data["batches"].values() for r in b["runs"]]
    for key, label, color, marker in [("disk", "全磁盘", "#aa4f19", "o"),
                                      ("mixed", "混合放置", "#007567", "D"),
                                      ("cpu", "CPU 卸载", "#184d80", "^")]:
        group = [r for r in rows if r["mode"] == key]
        ax.scatter([r["working_mib"]/1024 for r in group],
                   [r["wall_s"] for r in group], marker=marker, facecolor=color, s=50,
                   edgecolor="white", lw=.75, alpha=.9, label=label, zorder=3)
    ax.set(xlim=(1, max(7, max(r["working_mib"] for r in rows)/1024+.5)), ylim=(45, 115),
           xlabel="进程工作集采样峰值（GiB）", ylabel="进程耗时（秒）")
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.005), ncol=3, frameon=False,
              borderaxespad=0, handletextpad=.3)
    ax.grid(lw=.55, color="#D5DDE4")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#859299")
    ax.tick_params(length=0, pad=5)
    fig.savefig(ROOT / "analysis/charts/placement.png", dpi=330, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
