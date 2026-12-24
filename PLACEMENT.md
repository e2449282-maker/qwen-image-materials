# 按组件放置 Qwen Image 权重

在同一静物输入上，混合放置比全磁盘每张少等约 40 秒，代价是进程工作集峰值增加约 3.09 GiB。与 CPU 卸载直接对照时，一对更慢、一对更快。本对照限定了权重来源，[维护者说明](https://github.com/leejet/stable-diffusion.cpp/pull/2709#issuecomment-8034350245)引擎已经具备动态管理与磁盘回退能力。一般使用可保留自动调度。这里的相对加速仅以显式指定的配置为参照。

## 只改变权重存放方式

[核心代码](https://github.com/e2449282-maker/stable-diffusion.cpp/tree/df90a07/benchmarks/qwen_image)使用 [Windows Vulkan x64 4aaf34b](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1260-4aaf34b)。机器为 Ryzen 9 7945HX、16 GB 内存和 RTX 4060 Laptop GPU。固定 still-life、种子 4217、384×384、Q2_K、8 步 Euler、CFG 2.5、flow shift 3、CPU 随机数、8 线程、禁用预取、Vulkan0 和 5 GiB 受管理预算。三个配置都在 GPU 上计算。

| 配置 | 传给 sd-cli 的选项 | 权重存放策略 |
|---|---|---|
| CPU | `--offload-to-cpu` | 三个组件优先使用主机内存 |
| 磁盘 | `--params-backend disk` | 三个组件按需读取 |
| 混合 | `--params-backend diffusion=cpu,te=disk,vae=disk` | 扩散模型优先使用主机内存，编码器与 VAE 按需读取 |

每批顺序 A、B、B、A。第 1 与 2 次组成一对，第 4 与 3 次组成另一对。先算每对 B 耗时除以 A 耗时，再取中位数。工作集差为 A 减 B。每次启动独立进程，未做专门预热，也未清空操作系统文件缓存。顺序反转只能减轻顺序影响。三批均为独立对照，不跨批拼接比值。

| A 与 B | 首对 | 次对 | 配对速度比中位数 | 耗时节省中位数 | 工作集差中位数 |
|---|---:|---:|---:|---:|---:|
| [CPU 与磁盘](raw/placement-4aaf34b/) | 1.500× | 1.410× | 1.455× | 32.90 s | +4584.9 MiB |
| [混合与磁盘](raw/mixed-4aaf34b/) | 1.642× | 1.666× | 1.654× | 40.27 s | +3161.1 MiB |
| [混合与 CPU](raw/mixed-vs-cpu-4aaf34b/) | 0.990× | 1.024× | 1.007× | 0.50 s | −217.1 MiB |

![各进程工作集采样峰值与推理耗时](analysis/charts/placement.png)

混合与全磁盘组的采样阶段节省中位数为 40.125 秒，接近整次进程的 40.272 秒。扩散模型每步都参与计算，文本编码和 VAE 只在采样前后执行。该结果与扩散权重复用的解释相符。缺少实际磁盘读取量和 PCIe 传输计数，无法把全部收益归给某一种传输。混合与 CPU 直接对照时，首对慢了 0.64 秒，次对快了 1.65 秒。现有数据不足以宣称稳定领先。

## 复核与限制

- [12 次进程记录及配对统计](analysis/placement.json)对应各目录的 run.json、engine.log、host.csv、gpu.csv、image.png。psutil 7.2.2 以约 200 ms 间隔读取进程工作集和私有提交字节。前者包含驻留的共享页，后者包含可能不驻留的私有提交。两者均不等于系统总占用。nvidia-smi 另采集整卡占用。均可能漏掉瞬时峰值。
- [混合 DGL 实测](raw/dgl-mixed-4aaf34b/)采用与 CLI 相同的模块分配。脚本通过 --check 并实际运行，执行器内部计时 65.03 秒，未加入进程墙钟比值。12 张 CLI 图和 1 张混合 DGL 图的解码 RGB 均匹配[既有全磁盘 DGL 参考图](raw/upstream-4aaf34b/dgl.png)。这仅验证该输入的像素一致性。
- 离线复核需同级核心仓库、Python 3.10 以上和 Pillow。在资料仓库执行 `python tools/check_placement.py`，按原始目录重算并与归档比较。绘图需 Matplotlib，运行 `python tools/plot_placement.py`。实际重跑需另外安装 psutil，并按[核心复现说明](https://github.com/e2449282-maker/stable-diffusion.cpp/tree/df90a07/benchmarks/qwen_image)执行，使用独立输出目录。
- 以上增量实验与 0d71f96 正式三场景消融和 4aaf34b 预算复测分别统计。三个速度比的参照组不同，不能相乘。
