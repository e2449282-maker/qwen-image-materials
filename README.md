# Qwen-Image 单机优化课程设计资料

实验围绕 RTX 4060 Laptop 的 8 GB 显存，部署原版 Qwen-Image 并比较扩散权重量化、Euler 采样步数和显存管理预算。核心仓库使用 stable-diffusion.cpp 的固定上游提交，课程基准位于 `benchmarks/qwen_image`。

| 材料 | 位置 |
|---|---|
| 课程报告 | [Qwen-Image 实验报告](Qwen-Image-实验报告.pdf) |
| 答辩材料 | [Qwen-Image 答辩](Qwen-Image-答辩.pptx) |
| 原始数据 | [raw](raw/) |
| 本机截图 | [evidence](evidence/) |
| 权重与许可 | [SOURCES.md](SOURCES.md) |
| 决策与实验日志 | [LAB-NOTES.md](LAB-NOTES.md) |
| 上游改动说明 | [PR-DRAFT.md](PR-DRAFT.md) |

每个测量目录保留 `run.json`、`gpu.csv`、`engine.log`，成功运行另附 `image.png`。探索性试跑在名称中标有 pilot。截图工具以真实日志和出图文件为输入，截取本机 Win32 窗口。
