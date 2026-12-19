# 上游候选审阅稿

当前状态为本地候选，未提交 PR。目标为 [leejet/stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) 的 master。候选基于 4aaf34b，仅修改 docs/models/qwen_image.md。课程项目的基准、实测数据和测试脚本均独立保存。

## 标题

docs: explain disk-backed Qwen Image weights in DGL and the CLI

## 英文正文

The Qwen Image DGL template explicitly selects CPU parameter storage in three loaders. The legacy CLI example uses a single CPU offload flag. A reader trying to reduce host RAM use needs to know which setting to change in each interface.

Add a short note mapping the three DGL loaders to the equivalent legacy CLI option. Link to the existing weight residency guide and mention the reload cost. No changes to the defaults, model paths or runtime.

### Verification

- Checked both legacy CLI examples, all three loader calls in the Qwen Image text-to-image template and the relative link to the weight residency section at 4aaf34b.
- Used the Windows Vulkan x64 release master-1260-4aaf34b. Adapted the template with local model paths, Q2_K diffusion weights, a Qwen2.5-VL 7B Q3_K_S text encoder, the Qwen Image VAE and disk placement for all three components. Used the same still-life prompt, 384 × 384, seed 4217, CPU RNG, 8 Euler steps, CFG 2.5 and flow shift 3 across runs.
- Ran `sd-cli -M dgl --script disk.dgl --check` on the adapted template. Syntax and types passed. Ran it again without `--check` using `--backend vulkan0 --max-vram 3.5 --disable-prefetch --threads 8`. It saved a PNG.
- Ran the legacy CLI with `--params-backend disk` in place of `--offload-to-cpu` at 3.5 and 5 GiB managed budgets. Both outputs decoded to exactly the same RGB bytes as the DGL output. The original Q8_0 examples and Web UI were inspected only.

## 本地审阅清单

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
