# 实验原始记录

| 目录 | 内容 |
|---|---|
| sweep | 固定磁盘参数后端、关闭预取和内存映射的 B 基线。批次在基线结束后暂停，batch.json 保留原计划 |
| ablation | 相同参数策略、静物提示与种子的 S、Q、SQ、M，四张 PNG 和逐次测量均完整 |
| pilot-auto-fit | 自动参数放置条件下的宿主 RAM 容量失败 |
| pilot-disk | 使用显式磁盘后端和内存映射完成的探索性出图。引擎提供阶段耗时 |
| pilot-mmap | 磁盘后端加内存映射的额外试跑，保留失败记录 |
| pilot-interrupted | 批次暂停前留下的部分引擎输出 |

逐次图像、GPU 采样、日志和 JSON 存在对应子目录。主实验整理于 `comparison.csv`。`board_peak_mib` 是 nvidia-smi 每 200 ms 采样的整卡峰值，`wall_s` 为 CLI 端到端计时。相同组仍可能受系统文件缓存和热状态变化影响。
