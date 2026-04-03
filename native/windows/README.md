# Windows 平台原生组件

本目录用于存放 Windows 平台专用的原生组件，包括 SysVAD 虚拟音频驱动和音频桥接服务。

## 环境约束

**当前仓库代码在 Linux 环境下管理和编辑。** 所有 `.ps1`、`.cpp`、`.h` 等 Windows 专属文件的设计和编辑在 Linux 完成，但实际构建、签名、安装验证必须在 Windows 机器上执行。

## 目录结构

```
native/windows/
├── README.md                          # 本文件
├── sysvad-driver/                     # SysVAD 虚拟音频驱动
│   ├── README.md                      # 驱动构建与安装说明
│   ├── scripts/
│   │   ├── build-driver.ps1           # 构建驱动
│   │   ├── sync-upstream.ps1          # 同步微软上游 SysVAD 样例
│   │   ├── enable-testsigning.ps1     # 启用测试签名
│   │   ├── install-driver.ps1         # 安装驱动
│   │   └── uninstall-driver.ps1       # 卸载驱动
│   ├── EndpointsCommon/               # 驱动端点公共实现
│   └── TabletAudioSample/             # 驱动示例工程
└── audio-bridge/                      # 用户态音频桥接服务（C++）

native/
└── wil/                               # SysVAD 构建所需的 WIL 头文件
```

## 前置条件

在 Windows 机器上构建和安装驱动需要：

1. **Windows 10/11**（建议 22H2 或更新版本）
2. **Visual Studio 2022**（安装时勾选 "使用 C++ 的桌面开发"）
3. **Windows Driver Kit (WDK)**（与 VS2022 版本匹配，建议 WDK 10.22621.0 或更新）
4. **测试签名模式**：开发阶段需要启用测试签名，因为驱动没有正式代码签名
5. **管理员权限**：安装驱动需要管理员权限
6. **WIL 头文件**：需存在于 `native/wil/include/`

## 快速验证流程（Task 1 闸门）

在 Windows 机器上执行以下步骤，验证 SysVAD 样例能正常构建和安装：

```powershell
# 0. 首次同步微软上游 SysVAD 样例
powershell -File native/windows/sysvad-driver/scripts/sync-upstream.ps1

# 1. 构建驱动（生成 .sys .inf .cat）
powershell -File native/windows/sysvad-driver/scripts/build-driver.ps1

# 2. 启用测试签名（需要管理员权限，仅开发阶段需要）
powershell -File native/windows/sysvad-driver/scripts/enable-testsigning.ps1

# 3. 安装驱动
powershell -File native/windows/sysvad-driver/scripts/install-driver.ps1

# 4. 验证驱动是否枚举成功
powershell -Command "Get-PnpDevice | Where-Object { \$_.FriendlyName -like '*SysVAD*' } | Format-Table -AutoSize"
```

如果以上步骤全部通过，说明驱动可行性闸门通过，可以继续 Task 2 的双端点裁剪工作。

## GitHub Actions 产物

Windows 构建现在会额外产出一个完整测试包：

`MusicPlayer-windows-test-package.zip`

包内包含：

- `MusicPlayer.exe`
- `audio-bridge.exe`
- `native/windows/` 驱动源码、脚本与说明
- `native/wil/` 头文件依赖
- `INSTALL-WINDOWS.md` 安装步骤

这个包的目标不是替代正式安装器，而是让你在 Windows 测试机上直接下载、解压并开始执行驱动构建与安装验证。

## 重要限制

- **一期仅限本机开发验证**，不进行正式签名和公开发布
- 进入企业内部分发或公开发布前，必须单独复核 SysVAD 样例许可、驱动签名与安装策略
- 当前设计固定 `48kHz / stereo / PCM` 格式，不做多声道或独占模式优化

## 下一步

参见 [sysvad-driver/README.md](sysvad-driver/README.md) 了解驱动构建细节。
