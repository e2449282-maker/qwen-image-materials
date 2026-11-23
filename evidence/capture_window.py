"""Open a local evidence viewer and capture its Win32 window to PNG."""

import argparse
import ctypes
import json
from pathlib import Path
import re
import tkinter as tk

from PIL import Image, ImageGrab, ImageTk


def evidence(path):
    if path.is_file():
        return "Local Hardware Verification", path.read_text(encoding="utf-8-sig"), None
    run = json.loads((path / "run.json").read_text(encoding="utf-8"))
    log = (path / "engine.log").read_text(encoding="utf-8", errors="replace")
    keep = ("runtime backend", "sampling completed", "vae decode graph completed", "images saved",
            "capacity exceeded", "generate failed", "compute buffer size")
    relevant = [line for line in log.splitlines() if any(term in line for term in keep)]
    relevant = [re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", line) for line in relevant]
    image = path / "image.png"
    wall = f"{run['wall_s']:.2f} s" if run["wall_s"] is not None else "not recorded"
    peak = (f"{run['board_peak_mib']} MiB ({run['gpu_samples_during_run']} samples)"
            if run["board_peak_mib"] is not None else "not recorded")
    desc = (
        f"{run['started_utc']}\n"
        f"{run['weight']}  /  {run['steps']} Euler steps  /  seed {run['seed']}\n"
        f"{run['width']} x {run['height']}  /  budget {run['max_vram_gib']} GiB\n"
        f"Exit status: {run['exit_code']}   Wall-clock: {wall}\n"
        f"Board peak: {peak}\n"
    )
    if run["image_sha256"]:
        desc += f"Image SHA-256: {run['image_sha256'][:20]}...\n"
    return run["id"], desc + "\nEngine log (excerpt)\n\n" + "\n".join(relevant[-9:]), image if image.exists() else None


def capture(source, target):
    title, body, image_path = evidence(source)
    app = tk.Tk()
    app.title(f"Qwen-Image / {title}")
    app.geometry("1150x625+30+30")
    app.configure(bg="#121820")
    header = tk.Label(app, text=f"Qwen-Image  /  {title}", font=("Segoe UI", 20, "bold"),
                      bg="#121820", fg="#eeeeee")
    header.pack(anchor="w", padx=24, pady=16)
    pane = tk.Frame(app, bg="#121820")
    pane.pack(fill="both", expand=True, padx=22, pady=(0, 18))
    if image_path is not None:
        with Image.open(image_path) as rendered:
            rendered.thumbnail((384, 384))
            picture = ImageTk.PhotoImage(rendered)
        tk.Label(pane, image=picture, bg="#121820").pack(side="right", padx=(16, 0))
    text = tk.Text(pane, wrap="word", font=("Consolas", 13), bg="#121820", fg="#dddddd",
                   borderwidth=0, padx=2, pady=2)
    text.insert("1.0", body)
    text.configure(state="disabled")
    text.pack(side="left", fill="both", expand=True)
    app.update()
    hwnd = ctypes.windll.user32.GetParent(app.winfo_id()) or app.winfo_id()
    ImageGrab.grab(window=hwnd).save(target)
    app.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    capture(args.source, args.target)
