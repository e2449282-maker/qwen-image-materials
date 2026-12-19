# 上游候选审阅稿

当前状态为本地候选，未提交 PR。目标为 [leejet/stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) 的 master。候选基于 4aaf34b，仅修改 docs/models/qwen_image.md。课程项目的基准、实测数据和测试脚本均独立保存。

## 标题

docs: explain disk-backed Qwen Image weights in DGL and the CLI

## 英文正文

## Summary

The Qwen Image guide shows two ways to keep weights in host RAM. The legacy CLI example uses `--offload-to-cpu`, while the DGL template sets `params_backend = "cpu"` separately in three loaders. The guide doesn't say where to change those settings if the weights put too much pressure on RAM.

Add a short note to `docs/models/qwen_image.md` showing how to switch to disk-backed weights in each example. Link to the shared weight residency guide for the reload behavior. No runtime or default changes.

## Related Issue / Discussion

None.

## Additional Information

Verified on Windows with the Vulkan x64 release `master-1260-4aaf34b`:

- Set `params_backend = "disk"` in `load_dit`, `load_text_encoder` and `load_vae` in a local copy of the text-to-image template. `sd-cli -M dgl --script disk.dgl --check` passed. Running the script without `--check` at `--max-vram 3.5` saved a PNG.
- Replaced `--offload-to-cpu` with `--params-backend disk` in the legacy CLI. Runs at `--max-vram 3.5` and `--max-vram 5` produced the same decoded RGB bytes as the DGL run.

All three runs used the same prompt and seed (4217), Q2_K diffusion weights, a Qwen2.5-VL 7B Q3_K_S encoder, the Qwen Image VAE, 384 × 384 and 8 Euler steps. The original Q8_0 commands and the relative link were checked by inspection only. Host RAM savings weren't measured.

## Checklist

- [ ] I have read and confirmed this PR follows the [contribution guidelines](https://github.com/leejet/stable-diffusion.cpp/blob/master/CONTRIBUTING.md).
- Model support checklist item does not apply. This change only documents existing behavior.

---

## 本地审阅清单（不属于英文正文）

上方按上游现行模板组织，保留未勾选的本人审阅项。写法参考 [#1751](https://github.com/leejet/stable-diffusion.cpp/pull/1751) 对参数组合的说明，以及 [#2504](https://github.com/leejet/stable-diffusion.cpp/pull/2504) 将实际执行与静态检查分开的做法。

1. 阅读 [上游贡献规范](https://github.com/leejet/stable-diffusion.cpp/blob/master/CONTRIBUTING.md)。按其要求，提交者在发布前须逐行理解和审阅 AI 辅助改动。此草稿和候选文档由 AI 辅助编写，尚待本人审阅。
2. 重点确认 DGL 的三个加载调用、CLI 的替换选项和反复加载代价。实测脚本、命令、原图及边界条件见[单独复测](raw/upstream-4aaf34b/)。这里没有测量主机 RAM 降幅，正文不承诺具体节省量或必然避免容量失败。
3. [已合并的通用说明 #1751](https://github.com/leejet/stable-diffusion.cpp/pull/1751) 和 [维护者对特定显卡数据的反馈 #2234](https://github.com/leejet/stable-diffusion.cpp/pull/2234) 可作范围参考。历史案例不能保证合并。
4. 以下命令从本机项目根目录执行。分支尚未推到个人 fork，公开克隆中没有此分支。

```powershell
git -C qwen-image-core log --oneline 4aaf34b..pr/qwen-image-disk-placement
git -C qwen-image-core diff --check 4aaf34b...pr/qwen-image-disk-placement
git -C qwen-image-core diff 4aaf34b...pr/qwen-image-disk-placement -- docs/models/qwen_image.md
```

本人批准后还需核对最新 master、重复 PR 和冲突。由个人 fork 的独立分支发起，允许维护者编辑，课程答题框、报告及仓库按实际状态更新。
