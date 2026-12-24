"""Render report figures from samples. Requires Pillow and Windows fonts."""
import csv
import json
from pathlib import Path
from statistics import median
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis/charts/course"
OUT.mkdir(exist_ok=True, parents=True)
NAVY, BLUE, TEAL, RUST, GRID = "#142e45", "#316290", "#007c73", "#ba531a", "#ccd7df"
CASES = ["still-life", "sign", "landscape"]
CN = ["静物", "店招", "风景"]


def load(path):
    return json.loads((ROOT / path).read_text("utf-8"))


def csv_rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=20)
def font(size, latin):
    return ImageFont.truetype("times.ttf" if latin else "simhei.ttf", size)


class Chart:
    def __init__(self, height):
        self.im = Image.new("RGB", (2400, height), "white")
        self.d = ImageDraw.Draw(self.im)

    def label(self, x, y, value, size=53, color=NAVY, anchor="mm"):
        value = str(value)
        kwargs = dict(font=font(size, value.isascii()), anchor=anchor)
        bounds = self.d.textbbox((x, y), value, **kwargs)
        if bounds[0] < 0 or bounds[1] < 0 or bounds[2] > self.im.width or bounds[3] > self.im.height:
            raise ValueError((value, bounds))
        self.d.text((x, y), value, fill=color, **kwargs)

    def save(self, name):
        self.im.save(OUT / (name + ".png"), dpi=(360, 360))


def flow():
    g = Chart(980)
    blocks = [
        ("提示词与种子", "正向文本、空负向文本", "CPU 生成初始噪声"),
        ("条件编码", "Qwen2.5-VL", "一次编码，跨步复用"),
        ("迭代去噪", "扩散模型 + Euler", "20 步、8 步或 6 步"),
        ("解码与写出", "VAE 恢复 RGB", "384 × 384 PNG"),
    ]
    for i, (head, a, b) in enumerate(blocks):
        x = 278 + i * 613
        color = TEAL if i == 2 else NAVY
        g.d.rectangle((x-263, 24, x+263, 387), fill="#e6f5f1" if i == 2 else "#eff4f8",
                      outline=color, width=5)
        for y, txt in [(109, head), (222, a), (304, b)]:
            g.label(x, y, txt, 61 if y == 109 else 46, color)
        if i < 3:
            g.d.line((x+264, 205, x+336, 205), fill=NAVY, width=8)
            g.d.polygon([(x+310, 184), (x+346, 205), (x+310, 226)], fill=NAVY)
    for i, (k, txt) in enumerate([
            ("权重存储", "GGUF 文件 → 主机缓冲区 → Vulkan 设备，按预算分段装入"),
            ("优化变量", "扩散权重位宽、Euler 迭代次数、管理显存预算"),
            ("独立计量", "进程计时与日志、整卡显存采样、PNG 解码与像素核对")]):
        y = 523 + 171*i
        g.d.line((26, y-82, 2374, y-82), fill=GRID, width=4)
        g.label(200, y, k, 56, TEAL)
        g.label(458, y, txt, 55, NAVY, "lm")
    g.save("flow")


def bars(name, labels, series, limit, step, unit):
    pitch = 96 * len(series) + 64
    g = Chart(303 + pitch * len(labels))
    scale = 1710 / limit
    end = 125 + pitch * len(labels)
    for n, (key, color, _) in enumerate(series):
        x = 380 + n * 1930 / len(series)
        g.d.rectangle((x, 38, x+73, 85), fill=color)
        g.label(x+100, 61, key, 55, NAVY, "lm")
    for val in range(0, limit + 1, step):
        x = 380 + val * scale
        g.d.line((x, 129, x, end), fill=GRID, width=4)
        g.label(x, end+61, val, 56)
    g.label(2380, end+121, unit, 49, NAVY, "rm")
    for i, label in enumerate(labels):
        mid = 125 + pitch*(i+.5)
        g.label(326, mid, label, 55, NAVY, "rm")
        for j, (_, color, values) in enumerate(series):
            y = mid + (j - (len(series) - 1)/2) * 96
            right = 380 + scale * values[i]
            g.d.rectangle((380, y-34, right, y+34), fill=color)
            g.label(right+27, y, f"{values[i]:.2f}" if unit == "秒" else f"{values[i]:.0f}",
                    56, color, "lm")
    g.save(name)


def line_chart(name, samples, max_y, step, ytitle, height=825):
    g = Chart(height)
    left, top, base, right = 212, 113, height-144, 2302
    max_t = max(x for x, _ in samples)
    yscale = (base-top)/max_y
    for y in range(0, max_y+1, step):
        pos = base - y*yscale
        g.d.line((left, pos, right, pos), fill=GRID, width=4)
        g.label(left-37, pos, y, 52, NAVY, "rm")
    g.label(18, 45, ytitle, 52, TEAL, "lm")
    for t in range(0, int(max_t)+1, 5 if max_t < 50 else 10):
        x = left + t*(right-left)/max_t
        g.label(x, base+57, t, 50)
    g.label(2380, base+111, "时间（秒）", 46, NAVY, "rm")
    g.d.line([(left+t*(right-left)/max_t, base-v*yscale) for t, v in samples],
             fill=TEAL, width=8, joint="curve")
    g.save(name)


def main():
    flow()
    wddm = [r for r in csv_rows("evidence/wddm-sd-cli-20261124-100936.csv")
            if r["engine"].endswith("engtype_3d")]
    from datetime import datetime
    ts = [datetime.fromisoformat(row["timestamp"]) for row in wddm]
    line_chart("pid", [((t-ts[0]).total_seconds(), float(row["util_percent"]))
                       for t, row in zip(ts, wddm)], 40, 10, "进程 GPU 引擎利用率（%）")
    rows = csv_rows("analysis/runs.csv")
    valid = {(r["case"], r["config"]): r for r in rows if r["success"] == "True"}
    labels = ["基线", "仅减步", "仅量化", "组合", "低预算"]
    configs = ["baseline", "steps", "quant", "combined", "memory"]
    bars("ablation", labels, [("各配置端到端耗时中位数", BLUE, [
        median(float(valid[c, k]["wall_s"]) for c in CASES) for k in configs])], 350, 50, "秒")
    bars("budget", CN, [(label, color, [int(valid[c, k]["board_peak_mib"]) for c in CASES])
                        for k, label, color in [("combined", "5 GiB 预算", BLUE),
                                                ("memory", "3.5 GiB 预算", TEAL)]], 7000, 1000, "MiB")
    example = valid["sign", "combined"]
    t0 = float(example["monitor_start_offset_s"])
    trace = csv_rows("raw/" + example["png"].replace("image.png", "gpu.csv"))
    points = [(float(m["monitor_seconds"])-t0, int(m["board_memory_mib"])) for m in trace]
    line_chart("trace", [(t, v) for t, v in points if 0 <= t <= float(example["wall_s"])],
               8000, 2000, "店招组合配置的整卡显存（MiB）")
    pairs = load("analysis/stream.json")["paired"]["ratios"]
    bars("stream", CN, [("第一对", BLUE, [100*v for v in pairs[::2]]),
                        ("第二对", TEAL, [100*v for v in pairs[1::2]])], 120, 20, "相对速度（%）")
    if (ROOT / "analysis/latency.json").is_file():
        groups = load("analysis/latency.json")["groups"]
        bars("repeat", CN, [(label, color, [median(g[key]["wall_s"] for g in groups
            if case in g[key]["id"]) for case in CASES])
            for key, label, color in [("baseline", "20 步基线", NAVY),
                                      ("combined", "8 步组合", BLUE),
                                      ("preview", "6 步预览", TEAL)]], 400, 50, "秒")


if __name__ == "__main__":
    main()
