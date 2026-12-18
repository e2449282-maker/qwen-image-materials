# 版本与许可

| 来源 | 固定版本或出处 | 许可及用途 |
|---|---|---|
| [Qwen-Image](https://huggingface.co/Qwen/Qwen-Image) | 2025 年 8 月发布的原版 20B 模型，技术报告 arXiv:2508.02324 | Apache-2.0，文生图 |
| [QuantStack Qwen-Image-GGUF](https://huggingface.co/QuantStack/Qwen-Image-GGUF/tree/257f261fa92593bed760aa6fa3f7921a49fea00f) | `257f261fa92593bed760aa6fa3f7921a49fea00f` | Apache-2.0，Q3_K_S、Q2_K 与匹配 VAE |
| [mradermacher 文本编码器](https://huggingface.co/mradermacher/Qwen2.5-VL-7B-Instruct-GGUF/tree/cfa2baa09946b211c107e6e104948987a64dd2c1) | `cfa2baa09946b211c107e6e104948987a64dd2c1` 的 Q3_K_S | 源模型 [Qwen2.5-VL-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct) 为 Apache-2.0，量化仓库用于复现 |
| [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp/tree/0d71f963af9c94941f4a67e8ea145935651dd756) | `0d71f963af9c94941f4a67e8ea145935651dd756`，Windows Vulkan x64 Release | MIT，执行与分段分配 |
| 自编实验输入 | 核心仓库的 `benchmarks/qwen_image/workloads.json` | 三条项目原创文本，每条固定一个种子。课程复现使用 |
| 本机实验输出 | `raw/` 与 `evidence/` | 本机生成的 PNG、运行日志和截图，课程复现使用 |
| [Windows GPU 计量说明](https://devblogs.microsoft.com/directx/gpus-in-the-task-manager/) | Microsoft DirectX Developer Blog | 说明 WDDM 整卡和引擎指标的读法 |
| [Roofline 模型](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-134.html) | Williams、Waterman、Patterson，UC Berkeley 技术报告 EECS-2008-134 | 课程性能建模参照；报告使用公式及本项目实测数据 |

具体文件名、字节数和 SHA-256 见核心仓库的 `benchmarks/qwen_image/assets.json`。下载使用公开镜像并按文件核对同一 SHA-256。Git 中记录文件指纹与来源。

课程要求来自《第8讲-最终版》原课件第 64、68–70 页。课件由课程提供，报告引用其评分与提交规范。
