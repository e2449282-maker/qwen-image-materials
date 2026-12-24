# Qwen Image 上游贡献记录

已向 leejet/stable-diffusion.cpp 的 master 提交 [PR #2709](https://github.com/leejet/stable-diffusion.cpp/pull/2709)。GitHub 显示的[文件差异](https://github.com/leejet/stable-diffusion.cpp/pull/2709/files)仅涉及 docs/models/qwen_image.md，新增 26 行。实际提交为 [1f2bbe2](https://github.com/e2449282-maker/stable-diffusion.cpp/commit/1f2bbe23c38b196edfc5c8c1d233ddc01da2215c)。文件名沿用早期草稿路径，以下正文按提交时内容存档。

## 维护者反馈与结论

2026 年 12 月 24 日，[维护者关闭了提案](https://github.com/leejet/stable-diffusion.cpp/pull/2709#issuecomment-8034350245)，未合并。引擎会结合当前可用内存和后续权重使用情况动态决定驻留位置，必要时回退至磁盘。将逐组件指定放置位置写成通用建议容易让读者误以为需要手工干预。因此本项目只把显式指定的放置方式作为可控实验条件，并保留原始 PR 内容供审阅。

## 验证与评审

- [组件放置实验及原始记录](PLACEMENT.md)包括 12 次 CLI 运行和一次混合 DGL 验证，输出像素均与全磁盘 DGL 参考图一致。
- [自动化检查](https://github.com/leejet/stable-diffusion.cpp/pull/2709/checks)与[评审记录](https://github.com/leejet/stable-diffusion.cpp/pull/2709#issuecomment-8023681894)可在 GitHub 查看。首次核对时 CodeRabbit 检查通过，PR 状态为 Open。是否合并以上游页面为准。
- 上游文档与个人 Fork 在起始版本内容相同。为避免带入额外的工作流变动，发布分支基于个人 Fork 主分支，已核对提交内容与审阅稿一致。

## docs: explain per-component weight placement for Qwen Image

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

- [x] I have read and confirmed this PR follows the [contribution guidelines](https://github.com/leejet/stable-diffusion.cpp/blob/master/CONTRIBUTING.md).
