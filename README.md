# Qwen-Image 单机优化课程设计资料

**个人项目 · [提交版 PDF](Qwen-Image-课程项目报告-提交版.pdf) · [可编辑 Word](Qwen-Image-课程项目报告-提交版.docx)**

报告共 32 页。第 7–10 页记录本机 GPU、提示词输入和成图过程。第 16–22 页给出五组性能数据和 15 张成图对照，第 28–30 页给出权重放置实验和离线复核命令，第 32 页列出正式批次的逐次记录。其余版本仅作历史存档。

本项目在 RTX 4060 Laptop GPU 上部署原版 Qwen-Image，比较扩散权重量化、Euler 采样步数和显存预算。从 Q3_K_S、20 步切换到 Q2_K、8 步后，三个场景的配对加速比中位数为 3.38 倍。各场景每种配置仅有一个有效样本。将管理预算从 5 调到 3.5 GiB 后，整卡峰值差中位数为 −1469 MiB，耗时差中位数为 +57.17 秒。

代码见[课程分支与复现指南](https://github.com/e2449282-maker/stable-diffusion.cpp/tree/course/qwen-image-benchmark/benchmarks/qwen_image)。正式实测使用[上游 Vulkan 发行版 0d71f96](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1117-0d71f96)。课程分支合入了后续上游更新，严格复测请使用上述发行版及 [assets.json](https://github.com/e2449282-maker/stable-diffusion.cpp/blob/course/qwen-image-benchmark/benchmarks/qwen_image/assets.json) 指定的文件。

正式版使用上游预编译包。Windows 的编译器、Vulkan SDK 及 CMake 参数见 [0d71f96 的构建流程](https://github.com/leejet/stable-diffusion.cpp/blob/0d71f963af9c94941f4a67e8ea145935651dd756/.github/workflows/build.yml)，可在文件内查找 `windows-latest-cmake`。本机复核覆盖发行包与四份权重的 SHA-256 校验，未自行编译该发行包。

两仓库早期提交沿用本机作者名 `lbx`，本轮新增提交使用 GitHub 账号 `e2449282-maker` 的 noreply 地址。未改写原提交。课程改动可从[基准与测试](https://github.com/e2449282-maker/stable-diffusion.cpp/commit/1ec2a4f03e9548d138b67de412fb739d914b4316)、[资产校验与自动回退](https://github.com/e2449282-maker/stable-diffusion.cpp/commit/f371544ca923e1b480cf2a39d17e3495f262068d)及[资料提交历史](https://github.com/e2449282-maker/qwen-image-materials/commits/main/)复核。

| 材料 | 位置 |
|---|---|
| 课程报告（六章模板终稿） | [Qwen-Image 最终项目报告](Qwen-Image-课程项目报告-提交版.pdf) |
| 可编辑报告 | [Qwen-Image 最终项目报告 Word 版](Qwen-Image-课程项目报告-提交版.docx) |
| 新增组件实验 | [混合配置与两种参照的 12 次 CLI 和 1 次 DGL 验证](PLACEMENT.md) |
| 早期演示材料（非提交附件） | [Qwen-Image 答辩](Qwen-Image-答辩.pptx) |
| 原始数据 | [raw](raw/) |
| 本机原生 GPU 截图、Windows 进程级计数 | [evidence](evidence/README.md) |
| 从提示词到本机输出的交互复现 | [local-demo](evidence/local-demo/) |
| 正式批次统计与图表 | [analysis](analysis/) |
| 权重与许可 | [SOURCES.md](SOURCES.md) |
| 决策与实验日志 | [LAB-NOTES.md](LAB-NOTES.md) |
| 新版独立复测 | [DGL 与 CLI 三张图、日志及像素复核](raw/upstream-4aaf34b/) |
| 上游 PR | [PR #2709](https://github.com/leejet/stable-diffusion.cpp/pull/2709) · [提交正文与评审记录](PR-DRAFT.md) |
| 12 月复测 | [跨日期控制复测](raw/validation-20261219/) / [同参重试](raw/validation-retry-20261219/) |
| 容量错误自动回退 | [真实部署日志及 PNG](raw/deployment-20261219/) |
| 资产与测试 | [五项资产校验](evidence/asset-verification-20261219.json) / [初版七项测试](evidence/unit-tests-20261219.txt) / [旧版十二项核心测试](evidence/unit-tests-4aaf34b.txt) / [最新 24 项测试](evidence/placement-tests.txt) |

正式批次为 `raw/controlled-20261124`。每个测量目录保留 `run.json`、`gpu.csv`、`engine.log`，成功运行另附 `image.png`。Task Manager 原生截图取自正式运行期间。11 月 23 日的自制查看器回看图属于诊断阶段资料。

## 从公开仓库复核报告

在空目录中执行以下命令。克隆时指定核心目录名，以便本机演示程序和报告中的命令找到脚本。离线复核已有数据只需要 Python 和 Pillow。

```powershell
git clone --branch course/qwen-image-benchmark https://github.com/e2449282-maker/stable-diffusion.cpp.git qwen-image-core
git clone https://github.com/e2449282-maker/qwen-image-materials.git
python -m pip install Pillow
python -m unittest discover -s qwen-image-core/benchmarks/qwen_image -v
python -m unittest discover -s qwen-image-materials/tools -v
python qwen-image-materials/tools/verify_archive.py
python qwen-image-materials/tools/check_upstream.py
python qwen-image-materials/tools/check_placement.py
```

当前核心测试 17 项、归档测试 7 项。主实验复核预期为 16 次尝试，首次 14 项成功、1 项失败，同参补跑后得到 15 张有效原图。脚本按工作负载重建命令，核对引擎和采样记录，在临时目录重算 summary.json 与 runs.csv 并比较内容。新版独立复核预期为三张图 RGB 一致，CLI 墙钟比为 1.473 倍，整卡峰值差为 +1484 MiB。组件实验单独核对 12 张 CLI 和 1 张混合 DGL 成图。混合对全磁盘的配对速度比中位数为 1.654，工作集差中位数为 +3161.1 MiB。各组数据独立统计。

后续验证的脚本、测试和说明使用 AI 辅助编写，并在本机用归档复算及 GPU 新实测验证。本次报告共 32 页。第 26–27 页为预算复测，第 28–29 页为组件放置和进程内存实验，第 30 页为离线复核与结论，第 31 页说明 AI 使用情况，第 32 页为正式批次原始记录。

重新出图时，按核心仓库指引把原始发行包、解压的运行环境及模型分别放入两个仓库同级的 `.work/binaries`、`.work/sd-vulkan`、`.work/models`，再执行报告第 3.9 节命令。

## 重建分析与答辩材料

在资料仓库中运行下列命令。两仓库应放在同级目录。分析需要 Pillow，作图需要 Matplotlib，报告与 PPT 另需 ReportLab 和 python-pptx。

```powershell
python tools/analyze_experiment.py raw/controlled-20261124 analysis --retry raw/controlled-retry-20261124
python tools/plot_experiment.py analysis raw evidence analysis/charts
python tools/plot_final_analysis.py analysis/summary.json analysis/charts
python tools/plot_upstream_memory.py
python tools/plot_placement.py
python tools/build_submission.py analysis analysis/charts --output .generated
```

生成脚本将统计内容和答辩材料写入 `.generated`。最终报告的可编辑源文件为 Word 六章模板版，含 11 月 26 日交互复现截图、12 月控制复测与自动回退证据、课程模型、新版 DGL 与 CLI 对比、按组件加载权重的实测及 AI 使用说明。提交用 PDF 由该 Word 文件导出。
