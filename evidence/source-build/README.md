# 本机源码构建验证

使用核心仓库 df90a07 的源码归档，推理实现最后一次修改为 4aaf34b，后端使用 gitlink 锁定的 ggml a89401226452b21f201c7f45eeed700d84748422。构建脚本为 [6b8b2d7](https://github.com/e2449282-maker/stable-diffusion.cpp/blob/6b8b2d74b1ca58c62c102f936d23a61f61b37325/benchmarks/qwen_image/build.ps1)。后续课程提交仅更改基准目录。构建采用本地源码归档，因此以源码提交、CMake 参数和二进制指纹识别版本。

使用 MSVC 19.50.35728.0、CMake 4.2.3、Ninja 1.12.1，Khronos Vulkan-Headers 1.4.328 和 SPIRV-Headers vulkan-sdk-1.4.328.1。链接库取自 conda-forge libvulkan-loader 1.4.370.0，glslc 来自 shaderc 2026.5。动态运行依赖本机显卡驱动。首次链接后针对 C4530 补上 /EHsc，使用最终构建脚本在同一构建目录重编译并再次链接。部分上游源文件仍有编译警告，见[构建摘录](build-excerpt.txt)。

在安装上述工具或对应 Vulkan SDK 的 x64 Developer PowerShell 中，从核心仓库根目录执行以下命令。

```powershell
git submodule update --init ggml
./benchmarks/qwen_image/build.ps1 -BuildDirectory build -Jobs 3 -CheckDevice
./build/bin/sd-cli.exe --list-devices
```

[设备枚举](devices.txt)返回 Vulkan0 对应 RTX 4060 Laptop GPU。使用本机生成的 CLI 和 6 步预览入口执行[店招任务](../../raw/source-preview/)，种子 1372，耗时 83.6293 秒。398 个 GPU 样本中峰值为 7332 MiB。解码后与固定发行版 0d71f96 同种子 6 步图像的 RGB 指纹一致。该次仅用于功能验证，不进入时延对照。详见[构建参数及指纹](manifest.json)。
