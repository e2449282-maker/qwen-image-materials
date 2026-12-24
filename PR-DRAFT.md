# Qwen Image 上游候选审阅稿

本地候选 `73b6b8a`，基于 `43c763e`。只改 `docs/models/qwen_image.md`，尚未推送候选分支或创建 PR。

## 标题

docs: explain per-component weight placement for Qwen Image

## 英文正文

## Summary

The Qwen Image examples put all three components on CPU-backed storage. If host RAM is tight, switching all of them to disk can mean reloading diffusion weights during sampling.

Document a middle ground in `docs/models/qwen_image.md`: keep CPU placement for the diffusion model and read Qwen2.5-VL and the VAE from disk. Map each DGL loader to its legacy CLI module and show how to switch all three to disk if needed. This leaves the compute backend and defaults unchanged.

## Related Issue / Discussion

None.

## Additional Information

- Checked the loader names, module aliases and weight residency link against `43c763e`.
- Ran an adapted text-to-image template with `sd-cli -M dgl --script mixed.dgl --check`, then ran it without `--check` on Windows Vulkan `4aaf34b`. It saved a PNG.
- Compared `--offload-to-cpu`, `--params-backend disk` and `--params-backend diffusion=cpu,te=disk,vae=disk` with the same prompt, seed 4217, Q2_K diffusion model, Q3_K_S text encoder, 384 × 384 output, eight Euler steps and a 5 GiB managed budget. All 12 CLI runs and the mixed DGL run matched the decoded RGB bytes of the disk-backed DGL reference.
- Mixed placement was faster than all-disk in both paired comparisons and used a larger process working set. It was not consistently faster than CPU placement. The guide makes no hardware-specific performance claims.

The original Q8_0 examples were inspected only. No Web UI or runtime changes.

## Checklist

- [ ] I have read and confirmed this PR follows the [contribution guidelines](https://github.com/leejet/stable-diffusion.cpp/blob/master/CONTRIBUTING.md).

---

## 本人审阅提示（不属于英文正文）

上游要求本人理解 AI 辅助改动后再确认。请对照[组件实验与原始数据](PLACEMENT.md)、[上游模板](https://github.com/leejet/stable-diffusion.cpp/blob/43c763e/dgl-templates/qwen_image/qwen-image-txt2img.dgl)和[权重驻留说明](https://github.com/leejet/stable-diffusion.cpp/blob/43c763e/docs/guides/backend.md#weight-residency)审阅。脚本与数据仅在课程仓库，候选只包含用户文档。发布前再检查最新 master、同类 PR 和冲突，并允许维护者编辑。

```powershell
git -C qwen-image-core log --oneline 43c763e..pr/qwen-image-weight-residency
git -C qwen-image-core diff --check 43c763e...pr/qwen-image-weight-residency
git -C qwen-image-core diff 43c763e...pr/qwen-image-weight-residency -- docs/models/qwen_image.md
```
