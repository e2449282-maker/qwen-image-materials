# Qwen-Image 单机优化课程设计资料

实验围绕 RTX 4060 Laptop 的 8 GB 显存，部署原版 Qwen-Image 并比较扩散权重量化、Euler 采样步数和显存管理预算。核心仓库使用 stable-diffusion.cpp 的固定上游提交，课程基准位于 `benchmarks/qwen_image`。

| 材料 | 位置 |
|---|---|
| 课程报告（六章模板终稿） | [Qwen-Image 最终项目报告](Qwen-Image-最终项目报告.pdf) |
| 可编辑报告 | [Qwen-Image 最终项目报告 Word 版](Qwen-Image-最终项目报告.docx) |
| 答辩材料 | [Qwen-Image 答辩](Qwen-Image-答辩.pptx) |
| 原始数据 | [raw](raw/) |
| 本机原生 GPU 截图、Windows 进程级计数 | [evidence](evidence/README.md) |
| 从提示词到本机输出的交互复现 | [local-demo](evidence/local-demo/) |
| 正式批次统计与图表 | [analysis](analysis/) |
| 权重与许可 | [SOURCES.md](SOURCES.md) |
| 决策与实验日志 | [LAB-NOTES.md](LAB-NOTES.md) |
| 上游改动说明 | [PR-DRAFT.md](PR-DRAFT.md) |
| 12 月复测 | [跨日期控制复测](raw/validation-20261219/) / [同参重试](raw/validation-retry-20261219/) |
| 容量错误自动回退 | [真实部署日志及 PNG](raw/deployment-20261219/) |
| 资产与测试 | [五项资产校验](evidence/asset-verification-20261219.json) / [七项测试](evidence/unit-tests-20261219.txt) |

正式批次为 `raw/controlled-20261124`。每个测量目录保留 `run.json`、`gpu.csv`、`engine.log`，成功运行另附 `image.png`。Task Manager 原生截图取自正式运行期间。11 月 23 日的自制查看器回看图属于诊断阶段资料。

## 重建分析与答辩材料

在资料仓库中运行下列命令。两仓库应放在同级目录。分析需要 Pillow，作图需要 Matplotlib，报告与 PPT 另需 ReportLab 和 python-pptx。

```powershell
python tools/analyze_experiment.py raw/controlled-20261124 analysis --retry raw/controlled-retry-20261124
python tools/plot_experiment.py analysis raw evidence analysis/charts
python tools/plot_final_analysis.py analysis/summary.json analysis/charts
python tools/build_submission.py analysis analysis/charts --output .generated
```

生成脚本将统计内容和答辩材料写入 `.generated`。最终报告的可编辑源文件为 Word 六章模板版，含 11 月 26 日交互复现截图、12 月真实控制复测与自动回退证据、课程模型及 AI 使用说明。提交用 PDF 由该 Word 文件导出。
