# 上游 PR 草稿

目标仓库为 [leejet/stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp)，目标分支为 `master`。本地候选分支为 `pr/qwen-image-low-memory`。课程基准脚本与真实原始数据记录于各自的课程仓库。

## 标题

docs: describe memory-constrained Qwen Image inference

## 正文

The Qwen Image guide currently demonstrates Q8_0 weights with CPU offload. On a memory-constrained Windows laptop, the initial auto-placement run on a Q2_K diffusion GGUF failed during segmented execution with a host RAM capacity error.

Add a short model-specific note describing a lower-memory starting resolution, disk-backed parameter placement, a managed Vulkan memory budget, and the trade-off from disabling prefetch. Link to the backend options guide.

### Verification

- Tested the relevant flags with the Windows Vulkan x64 release at `0d71f96`, on a GeForce RTX 4060 Laptop GPU with 8188 MiB of board memory.
- Generated a 384 × 384 PNG using the original Qwen Image Q3_K_S diffusion GGUF, Qwen2.5-VL 7B text encoder, and matching VAE with `--backend vulkan0 --params-backend disk --max-vram 5 --disable-prefetch`.
- Checked the relative documentation link and confirmed the options with `sd-cli --help`.
- On a separate December replay, the 5 GiB budget encountered host RAM capacity errors while the 3.5 GiB budget completed the same Q2_K 8-step workload. The managed budget is not a guarantee against host memory exhaustion.

## 审阅与发布

上游贡献规范要求贡献者审阅 AI 辅助改动并理解每一行。可用下列命令查看范围。

```powershell
git -C qwen-image-core log -1 pr/qwen-image-low-memory
git -C qwen-image-core diff master-1117-0d71f96 pr/qwen-image-low-memory -- docs/models/qwen_image.md
```

从个人 GitHub fork 发布候选分支后，向上游 `master` 创建 PR，按上游要求启用维护者编辑。提交前还应以当前上游分支检查改动是否已存在或发生冲突。课程资料仓库更新实际 PR 链接、日期与评审记录。
