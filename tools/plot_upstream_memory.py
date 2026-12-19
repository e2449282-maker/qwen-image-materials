"""Plot board memory over elapsed CLI time from the two 4aaf34b runs."""
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw" / "upstream-4aaf34b"


def trace(folder):
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    with (folder / "gpu.csv").open(encoding="utf-8-sig", newline="") as stream:
        points = [(float(r["monitor_seconds"]) - run["monitor_start_offset_s"],
                   int(r["board_memory_mib"])) for r in csv.DictReader(stream)]
    points = [(t, m) for t, m in points if 0 <= t <= run["wall_s"]]
    time, memory = zip(*points)
    if len(points) != run["gpu_samples_during_run"] or max(memory) != run["board_peak_mib"]:
        raise ValueError(f"Sample mismatch in {folder}")
    return time, memory


def main():
    names = {font.name for font in font_manager.fontManager.ttflist}
    cjk = next(font for font in ("SimSun", "Noto Serif CJK SC", "Source Han Serif SC",
                                "Microsoft YaHei", "PingFang SC") if font in names)
    plt.rcParams["font.family"] = ["Times New Roman" if "Times New Roman" in names
                                  else "DejaVu Serif", cjk]
    fig, ax = plt.subplots(figsize=(7.1, 3.05))
    fig.subplots_adjust(left=.103, right=.97, bottom=.2, top=.84)
    for key, directory, color in [
        ("SQ    5 GiB", "cli-5g/r01-still-life-combined", "#125780"),
        ("M    3.5 GiB", "cli/r01-still-life-memory", "#AC4B1E"),
    ]:
        t, m = trace(RAW / directory)
        ax.plot(t, m, color=color, lw=1.2, label=f"{key}     {max(m)} MiB")
        i = m.index(max(m))
        ax.scatter(t[i], m[i], s=27, color=color, edgecolors="white", lw=.7, zorder=5)
    ax.set(xlim=(0, 150), ylim=(0, 7500), xticks=range(0, 151, 15),
           yticks=range(0, 7501, 1500), xlabel="进程启动后的时间（秒）", ylabel="整卡显存（MiB）")
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=2, frameon=False,
              handlelength=2.5, borderaxespad=0)
    ax.grid(axis="y", lw=.55, color="#CCD6DF")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#859299")
    ax.tick_params(length=0, pad=5)
    fig.savefig(ROOT / "analysis/charts/upstream-memory.png", dpi=320, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
