# Qwen-Image 单机优化课程设计资料

**个人项目 · [提交版 PDF](final/Qwen-Image-课程项目报告-提交版.pdf) · [可编辑 Word](final/Qwen-Image-课程项目报告-提交版.docx)**

请使用 [final/](final/) 中的 30 页报告，根目录下的旧报告仅供历史核对。第 9–10 页为输入、运行与成图截图，第 13–14 页给出复现命令，第 15–21 页给出时延、吞吐与显存对照，第 22–24 页比较原始图像。

在 RTX 4060 Laptop GPU 上固定 384×384 和三条提示词。每个场景两轮，第二轮反转顺序。以下均为成功出图时间，加速比按同场景、同种子、同轮次先配对再取中位数。

| 配置 | 耗时中位数 | 对 20 步基线 | 使用建议 |
|---|---:|---:|---|
| Q3_K_S，20 步 | 322.41 s | 1.00× | 基线 |
| Q2_K，8 步 | 95.50 s | 3.36× | 日常生成，保留店内细节 |
| Q2_K，6 步 | 76.51 s | 4.20× | 快速检查文字与构图 |

[本机复测](raw/latency-0d71f96/)先预热 1 次。计划 18 次，第一次成功 17 次，风景首轮基线因主存容量不足退出。单独[同参补跑](raw/latency-retry-0d71f96/)后有 18 个有效结果。排除涉及补跑的整组后，另五个比值的中位数为 4.20×。[计算明细](analysis/latency.json)保留全部比值。将 8 步减至 6 步再加速 1.25×，不与旧版结果相乘。

另一个独立的[五组消融](analysis/runs.csv)给出固定 20 步量化的 1.55× 和固定 Q3_K_S 减步的 2.34×。Q2_K、8 步下把预算从 5 调到 3.5 GiB，整卡峰值少用 1469 MiB，单图多用 57.17 秒，三对输出像素一致。两项差值均取配对中位数。

代码见[课程分支与复现指南](https://github.com/e2449282-maker/stable-diffusion.cpp/tree/course/qwen-image-benchmark/benchmarks/qwen_image)。正式实测使用[上游 Vulkan 发行版 0d71f96](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1117-0d71f96)。课程分支合入了后续上游更新，严格复测请使用上述发行版及 [assets.json](https://github.com/e2449282-maker/stable-diffusion.cpp/blob/course/qwen-image-benchmark/benchmarks/qwen_image/assets.json) 指定的文件。

正式版使用上游预编译包。Windows 的编译器、Vulkan SDK 及 CMake 参数见 [0d71f96 的构建流程](https://github.com/leejet/stable-diffusion.cpp/blob/0d71f963af9c94941f4a67e8ea145935651dd756/.github/workflows/build.yml)，可在文件内查找 `windows-latest-cmake`。本机核验了 5 个文件指纹，另用课程分支编译了 Vulkan CLI，并独立完成[店招生成](raw/source-preview/)。源码构建与早期发行包分别统计。

两仓库早期提交沿用本机作者名 `lbx`，本轮新增提交使用 GitHub 账号 `e2449282-maker` 的 noreply 地址。未改写原提交。课程改动可从[基准与测试](https://github.com/e2449282-maker/stable-diffusion.cpp/commit/1ec2a4f03e9548d138b67de412fb739d914b4316)、[资产校验与自动回退](https://github.com/e2449282-maker/stable-diffusion.cpp/commit/f371544ca923e1b480cf2a39d17e3495f262068d)及[资料提交历史](https://github.com/e2449282-maker/qwen-image-materials/commits/main/)复核。

| 材料 | 位置 |
|---|---|
| 课程报告（六章模板终稿） | [Qwen-Image 最终项目报告](final/Qwen-Image-课程项目报告-提交版.pdf) |
| 可编辑报告 | [Qwen-Image 最终项目报告 Word 版](final/Qwen-Image-课程项目报告-提交版.docx) |
| 本机编译 | [工具链、运行结果和文件指纹](evidence/source-build/) |
| 预览与反向计时 | [18 个有效样本](analysis/latency.json) / [原始批次](raw/latency-0d71f96/) / [补跑](raw/latency-retry-0d71f96/) |
| 混合预取 | [12 次运行](raw/repeat-4aaf34b/) / [配对结果](analysis/stream.json) |
| 独立测试 | [核心与资料共 37 项](evidence/review-tests.txt) |
| 组件实验 | [混合配置与两种参照的 12 次 CLI 和 1 次 DGL 验证](PLACEMENT.md) |
| 早期演示材料（非提交附件） | [Qwen-Image 答辩](Qwen-Image-答辩.pptx) |
| 原始数据 | [raw](raw/) |
| 本机原生 GPU 截图、Windows 进程级计数 | [evidence](evidence/README.md) |
| 从提示词到本机输出的交互复现 | [local-demo](evidence/local-demo/) |
| 正式批次统计与图表 | [analysis](analysis/) |
| 权重与许可 | [SOURCES.md](SOURCES.md) |
| 决策与实验日志 | [LAB-NOTES.md](LAB-NOTES.md) |
| 新版独立复测 | [DGL 与 CLI 三张图、日志及像素复核](raw/upstream-4aaf34b/) |
| 上游 PR | [PR #2709](https://github.com/leejet/stable-diffusion.cpp/pull/2709) 已关闭，未合并 · [维护者反馈](https://github.com/leejet/stable-diffusion.cpp/pull/2709#issuecomment-8034350245) · [提交存档](PR-DRAFT.md) |
| 12 月复测 | [跨日期控制复测](raw/validation-20261219/) / [同参重试](raw/validation-retry-20261219/) |
| 容量错误自动回退 | [真实部署日志及 PNG](raw/deployment-20261219/) |
| 资产与测试 | [五项资产校验](evidence/asset-verification-20261219.json) / [初版七项测试](evidence/unit-tests-20261219.txt) / [旧版十二项核心测试](evidence/unit-tests-4aaf34b.txt) / [前一版 24 项测试](evidence/placement-tests.txt) |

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
python qwen-image-materials/tools/check_repeats.py
```

当前核心测试 26 项、归档测试 11 项。主实验复核预期为 16 次尝试，首次 14 项成功、1 项失败，同参补跑后得到 15 张有效原图。脚本按工作负载重建命令，核对引擎和采样记录，在临时目录重算 summary.json 与 runs.csv 并比较内容。新版独立复核预期为三张图 RGB 一致，CLI 墙钟比为 1.473 倍，整卡峰值差为 +1484 MiB。组件实验单独核对 12 张 CLI 和 1 张混合 DGL 成图。混合对全磁盘的配对速度比中位数为 1.654，工作集差中位数为 +3161.1 MiB。各组数据独立统计。

代码、排查、资料整理、制图与文档润色使用了 AI 辅助。数据来自本机实验。终稿第 4 章按配对测量、消融、质量检查和资源限制解释结果。第 4.2.1 节和第 4.3.1 节分别列出重复计时与消融实验的逐次记录，第 4.7.1 节给出补充成图对照。复核完成后可运行 `python qwen-image-materials/tools/plot_course.py` 重新生成 2400 像素宽的报告图表，需 Pillow 与 Windows 版黑体、Times New Roman 字体。

重新出图时，按核心仓库指引把原始发行包、解压的运行环境及模型分别放入两个仓库同级的 `.work/binaries`、`.work/sd-vulkan`、`.work/models`，再按报告第 3.9–3.12 节准备环境、核验资产并运行基准。预取实验另用第 3.13 节指定的发行包。

## 重建历史批次分析与演示材料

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
