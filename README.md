# Qwen-Image 单机优化课程设计资料

本项目在 RTX 4060 Laptop GPU 上部署原版 Qwen-Image，比较扩散权重量化、Euler 采样步数和显存预算。三个场景的配对加速比中位数为 3.38 倍。将管理预算从 5 调到 3.5 GiB 后，整卡峰值差中位数为 −1469 MiB，耗时差中位数为 +57.17 秒。

代码见[课程分支与复现指南](https://github.com/e2449282-maker/stable-diffusion.cpp/tree/course/qwen-image-benchmark/benchmarks/qwen_image)。正式实测使用[上游 Vulkan 发行版 0d71f96](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1117-0d71f96)。课程分支合入了后续上游更新，严格复测请使用上述发行版及 [assets.json](https://github.com/e2449282-maker/stable-diffusion.cpp/blob/course/qwen-image-benchmark/benchmarks/qwen_image/assets.json) 指定的文件。

两仓库在本机开发时使用 Git 作者名 `lbx`。课程改动可从[基准与测试](https://github.com/e2449282-maker/stable-diffusion.cpp/commit/1ec2a4f03e9548d138b67de412fb739d914b4316)、[资产校验与自动回退](https://github.com/e2449282-maker/stable-diffusion.cpp/commit/f371544ca923e1b480cf2a39d17e3495f262068d)及[资料提交历史](https://github.com/e2449282-maker/qwen-image-materials/commits/main/)复核。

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

## 从公开仓库复核报告

在空目录中执行以下命令。克隆时指定核心目录名，以便本机演示程序和报告中的命令找到脚本。离线复核已有数据只需要 Python 和 Pillow。

```powershell
git clone --branch course/qwen-image-benchmark https://github.com/e2449282-maker/stable-diffusion.cpp.git qwen-image-core
git clone https://github.com/e2449282-maker/qwen-image-materials.git
python -m unittest discover -s qwen-image-core/benchmarks/qwen_image -v
python -m pip install Pillow
python qwen-image-materials/tools/analyze_experiment.py qwen-image-materials/raw/controlled-20261124 recheck --retry qwen-image-materials/raw/controlled-retry-20261124
```

应看到七项测试通过及 15/15 张 PNG 校验成功。重新出图时，按核心仓库指引把原始发行包、解压的运行环境及模型分别放入两个仓库同级的 `.work/binaries`、`.work/sd-vulkan`、`.work/models`，再执行报告第 3.9 节命令。

## 重建分析与答辩材料

在资料仓库中运行下列命令。两仓库应放在同级目录。分析需要 Pillow，作图需要 Matplotlib，报告与 PPT 另需 ReportLab 和 python-pptx。

```powershell
python tools/analyze_experiment.py raw/controlled-20261124 analysis --retry raw/controlled-retry-20261124
python tools/plot_experiment.py analysis raw evidence analysis/charts
python tools/plot_final_analysis.py analysis/summary.json analysis/charts
python tools/build_submission.py analysis analysis/charts --output .generated
```

生成脚本将统计内容和答辩材料写入 `.generated`。最终报告的可编辑源文件为 Word 六章模板版，含 11 月 26 日交互复现截图、12 月真实控制复测与自动回退证据、课程模型及 AI 使用说明。提交用 PDF 由该 Word 文件导出。
