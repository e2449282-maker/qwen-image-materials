# 本机 GPU 证据

| 文件 | 取得方式 | 用于核对 |
|---|---|---|
| taskmgr-rtx4060-live.jpg | Windows Graphics Capture 直接截取运行期间的 Taskmgr 原生窗口 | RTX 4060 整卡 3D、Copy、专用显存曲线 |
| taskmgr-rtx4060-live.json | 捕获时记录的 UTC、窗口进程与原始 SHA-256 | 截图与正式运行区间的时间对应 |
| wddm-sd-cli-20261124-100936.csv | Windows GPU Engine 性能计数器，按 sd-cli.exe 实际 PID 筛选 | 推理进程自身的 GPU 活动 |
| wddm-sd-cli-20261124-100936.json | 计数器的 PID、采样起始、场景和显卡 | 按进程复核 |
| local-hardware.txt | 本机设备查询结果 | 驱动与 Vulkan 设备对应 |
| *-window.png | 11 月 23 日实验回看窗口。窗口内显示已保存的 PNG 和日志摘录 | 早期试跑回看 |

原生 GPU 截图按原样保存。运行编号通过截图 UTC 与每次 run.json 的启动及耗时区间关联。Windows 任务管理器显示的是整卡指标。进程归属由 Windows GPU Engine 的 PID 与推理日志补充，量化峰值使用 nvidia-smi 逐次记录。
