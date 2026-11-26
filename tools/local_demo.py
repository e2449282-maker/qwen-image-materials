"""Generate a local Qwen-Image result from a prompt typed in the demonstration window."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

CORE = Path(__file__).resolve().parents[2] / "qwen-image-core/benchmarks/qwen_image"
sys.path.insert(0, str(CORE))
from benchmark import SUITE, WEIGHTS, command

BG = "#f2f5f7"
INK = "#173447"


class Demo:
    def __init__(self, window, args):
        self.window, self.args = window, args
        self.suite = json.loads(SUITE.read_text(encoding="utf-8"))
        self.config = next(item for item in self.suite["configs"] if item["id"] == "combined")
        self.events = Queue()
        self.started = self.log_path = self.photo = None
        window.title("Qwen-Image 本机文生图复现实验")
        window.geometry("1152x648+35+35")
        window.configure(bg=BG)
        self.create_widgets()
        window.after(250, self.refresh)

    def label(self, parent, text, size=11, bold=False):
        return tk.Label(parent, text=text, background=BG, foreground=INK,
                        font=("Microsoft YaHei", size, "bold" if bold else "normal"))

    def create_widgets(self):
        main = tk.Frame(self.window, bg=BG)
        main.pack(fill="both", expand=True, padx=26, pady=20)
        self.label(main, "Qwen-Image 本机文生图复现", 22, True).pack(anchor="w")
        self.label(main, "RTX 4060 Laptop  ·  Vulkan0  ·  Q2_K  ·  Euler 8 步  ·  Seed 1372").pack(
            anchor="w", pady=(4, 15))
        body = tk.Frame(main, bg=BG)
        body.pack(fill="both", expand=True)
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 22))
        right = tk.Frame(body, bg=BG)
        right.pack(side="right", anchor="n")
        self.label(left, "输入提示词", bold=True).pack(anchor="w")
        self.prompt = tk.Text(left, font=("Segoe UI", 12), height=6, width=46, wrap="word",
                              bd=1, relief="solid", padx=10, pady=8, foreground=INK, background="white")
        self.prompt.pack(fill="x", pady=(5, 10))
        self.button = ttk.Button(left, text="生成图像", command=self.generate)
        self.button.pack(anchor="w")
        self.label(left, "推理状态", bold=True).pack(anchor="w", pady=(18, 4))
        self.status = tk.StringVar(value="等待输入")
        tk.Label(left, textvariable=self.status, font=("Microsoft YaHei", 11, "bold"),
                 background=BG, foreground="#00645e").pack(anchor="w")
        self.trace = tk.StringVar(value="输出规格 384×384 PNG · 显存预算 5 GiB")
        tk.Label(left, textvariable=self.trace, font=("Consolas", 10), justify="left",
                 wraplength=590, foreground=INK, background=BG).pack(anchor="w", pady=(8, 0))
        self.label(right, "生成结果", bold=True).pack(anchor="w")
        holder = tk.Frame(right, width=386, height=386, background="white",
                          highlightthickness=1, highlightbackground="#cbd6da")
        holder.pack(pady=(5, 0))
        holder.pack_propagate(False)
        self.preview = tk.Label(holder, text="等待生成", background="white", foreground="#59717b",
                                font=("Microsoft YaHei", 12))
        self.preview.pack(fill="both", expand=True)

    def generate(self):
        user_prompt = self.prompt.get("1.0", "end-1c").strip()
        if not user_prompt:
            self.status.set("请输入提示词")
            return
        run_dir = self.args.output / datetime.now().strftime("demo-%Y%m%d-%H%M%S-%f")
        run_dir.mkdir(parents=True)
        self.log_path = run_dir / "engine.log"
        self.started = time.perf_counter()
        self.prompt.configure(state="disabled")
        self.button.configure(state="disabled")
        self.preview.configure(image="", text="推理运行中")
        self.trace.set("正在启动本机 sd-cli.exe")
        threading.Thread(target=self.run, args=(run_dir, user_prompt), daemon=True).start()

    def run(self, run_dir, prompt):
        output = run_dir / "image.png"
        options = command(self.args.cli.resolve(), self.args.models, self.suite,
                          {"prompt": prompt, "seed": 1372}, self.config, output, "vulkan0")
        started = datetime.now(timezone.utc).isoformat()
        code, pid, digest, failure = None, None, None, None
        clock = time.perf_counter()
        try:
            with self.log_path.open("wb") as stream:
                child = subprocess.Popen(options, stdout=stream, stderr=subprocess.STDOUT,
                                         creationflags=subprocess.CREATE_NO_WINDOW)
                pid = child.pid
                self.events.put(("pid", pid))
                try:
                    code = child.wait(timeout=1800)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                    raise
            if code != 0:
                raise RuntimeError(f"sd-cli 退出码 {code}，见 engine.log")
            with Image.open(output) as image:
                if image.size != (384, 384):
                    raise ValueError(f"实际输出尺寸为 {image.size}")
                image.verify()
            digest = sha256(output.read_bytes()).hexdigest()
        except Exception as error:
            failure = str(error)
        result = {"started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
                  "wall_s": round(time.perf_counter() - clock, 3), "exit_code": code, "pid": pid,
                  "backend": "vulkan0", "seed": 1372, "prompt": prompt, "steps": 8, "max_vram_gib": 5,
                  "width": 384, "height": 384, "command": options, "image_sha256": digest, "error": failure}
        (run_dir / "run.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.events.put(("finished", (output, result, run_dir.name)))

    def refresh(self):
        if self.started is not None:
            self.status.set(f"本机 GPU 推理中 · 已用 {time.perf_counter() - self.started:.0f} 秒")
        try:
            while True:
                key, value = self.events.get_nowait()
                if key == "pid":
                    self.trace.set(f"sd-cli.exe PID {value} · Vulkan0\n模型正在读取和计算，详细输出写入 engine.log。")
                else:
                    self.finish(*value)
        except Empty:
            pass
        self.window.after(250, self.refresh)

    def finish(self, output, result, name):
        self.started = None
        self.prompt.configure(state="normal")
        self.button.configure(state="normal")
        if result["error"]:
            self.status.set("生成失败")
            self.trace.set(result["error"])
            self.preview.configure(image="", text="查看 engine.log")
            return
        with Image.open(output) as image:
            self.photo = ImageTk.PhotoImage(image)
        self.preview.configure(image=self.photo, text="")
        self.status.set(f"生成完成 · {result['wall_s']:.2f} 秒 · 退出码 0")
        self.trace.set(f"{name}\n{output.name} · 384×384\nSHA-256 {result['image_sha256'][:24]}…")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.cli.is_file() or any(not (args.models / WEIGHTS[key]).is_file()
                                     for key in ("q2", "encoder", "vae")):
        parser.error("Cannot find the runtime, Q2_K diffusion weights, encoder, or VAE")
    app = tk.Tk()
    Demo(app, args)
    app.mainloop()


if __name__ == "__main__":
    main()
