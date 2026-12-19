# 新版 Vulkan 的 Qwen Image 磁盘权重验证

2026 年 12 月 19 日，使用 [master-1260-4aaf34b](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1260-4aaf34b) 的 Windows Vulkan x64 包。压缩包 SHA-256 为 `fe1de19e516005743af2af8f085bed9ca44eac6dad8f4f2d7f24abe8493ea8d5`。这一组验证单独保存，报告主表仍来自 0d71f96 的三场景配对实验。

## 结果

| 路径 | 显存管理预算 | 用时（秒） | 编码 / 采样 / 解码（秒） | 整卡峰值（MiB） | 原图及日志 |
|---|---:|---:|---|---:|---|
| DGL | 3.5 GiB | 144.42（执行器内部） | 7.15 / 134.99 / 0.980 | 未采集 | [PNG](dgl.png) · [日志](dgl.log) |
| CLI M | 3.5 GiB | 143.933（进程墙钟） | 6.57 / 135.18 / 0.991 | 5246 | [原始目录](cli/r01-still-life-memory/) |
| CLI SQ | 5 GiB | 97.6958（进程墙钟） | 6.93 / 88.72 / 0.756 | 6730 | [原始目录](cli-5g/r01-still-life-combined/) |

![本机 DGL 输出，红杯、蓝瓶与柠檬](dgl.png)

三张图统一解码为 384 × 384 RGB，逐字节相同，RGB SHA-256 为 `2089b4b64214d06a3555ca7415bc9934af00518b9f2160ec756b1f3d36d6da2f`。这仅验证同一输入在三种执行设置下的一致性。没有运行示例默认的 Q8_0、1024 × 1024 或 Web UI。

CLI 仅变更预算及输出目录。5 GiB 的墙钟减少 46.24 秒（32.1%），其中采样阶段减少 46.46 秒，其他开销略有增加。整卡峰值上升 1484 MiB。两次启动前分别占用 1607 和 1603 MiB，推理期间每 200 ms 采样，共 700 和 475 点。管理预算覆盖引擎管理的内存，整卡采样还计入驱动等占用。较高预算可能减少重新读入权重的开销，但未采集传输字节计数，无法分离磁盘、缓存、总线各自的贡献。

CLI 测试顺序为 M 后 SQ，每项一次，先运行的 DGL 可能影响文件缓存。这里只比较 CLI 的两次墙钟。不能把 DGL 内部计时与墙钟相除，也不能由此推断版本升级的普遍收益。原始 run.json 的阶段字段由旧解析器采集，保留其空值。上表按新日志的 `encode_prompt`、`sample`、`vae_decode` 事件离线重算。

## 复核与重跑

从两仓库的父目录执行 `python qwen-image-materials/tools/check_upstream.py` 即可离线核对。实机运行需按核心仓库的 assets.json 准备 Q2_K、Qwen2.5-VL Q3_K_S 及对应 VAE。使用新目录保存复测，避免覆盖归档。

```powershell
$cli = ".work/sd-1260/sd-cli.exe"
$src = "qwen-image-materials/raw/upstream-4aaf34b/disk.dgl"
New-Item -ItemType Directory -Path replay-1260 -ErrorAction Stop
(Get-Content -LiteralPath $src -Raw -Encoding utf8).Replace("qwen-image-materials/raw/upstream-4aaf34b/dgl.png", "replay-1260/dgl.png") | Set-Content -Encoding utf8NoBOM replay-1260/disk.dgl
& $cli -M dgl --script replay-1260/disk.dgl --check
& $cli -M dgl --script replay-1260/disk.dgl --backend vulkan0 --max-vram 3.5 --disable-prefetch --threads 8 -v
foreach ($cfg in "memory","combined") {
  python qwen-image-core/benchmarks/qwen_image/benchmark.py --cli $cli --models .work/models --output "replay-1260/$cfg" --case still-life --config $cfg
}
```

命令使用 PowerShell 7。DGL 文件由[上游模板](https://github.com/leejet/stable-diffusion.cpp/blob/4aaf34b/dgl-templates/qwen_image/qwen-image-txt2img.dgl)修改路径、输入、随机数、尺寸、步数与三个加载器的权重位置而来。脚本和日志仅作为课程证据。
