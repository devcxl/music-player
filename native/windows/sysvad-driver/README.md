# SysVAD 虚拟音频驱动

本目录包含微软 `audio/sysvad` 上游样例以及本仓库后续定制所需的脚本和说明。

## 当前状态

- 已同步 `Windows-driver-samples/audio/sysvad` 样例主体
- 已保留本仓库自定义的 `scripts/` 和 `.gitignore`
- 尚未在 Windows 机器上完成 WDK 构建与安装验证

## 关键依赖

除了 `audio/sysvad` 本体，微软样例还依赖 **WIL** 头文件。按当前仓库目录结构，WIL 需要出现在：

```text
native/wil/include/
```

如果该目录不存在，驱动工程即使源码完整，也会在编译阶段失败。

## 目录结构

```text
sysvad-driver/
├── README.md
├── scripts/
│   ├── sync-upstream.ps1      # 同步微软上游 SysVAD 样例
│   ├── build-driver.ps1       # 构建驱动
│   ├── enable-testsigning.ps1 # 启用测试签名
│   ├── install-driver.ps1     # 安装驱动
│   └── uninstall-driver.ps1   # 卸载驱动
├── EndpointsCommon/
├── TabletAudioSample/
├── APO/
├── KeywordDetectorAdapter/
├── Package/
└── sysvad.sln
```

## Windows 机器上的推荐执行顺序

```powershell
# 1. 同步上游 SysVAD 样例，并补齐 WIL 依赖
powershell -File native/windows/sysvad-driver/scripts/sync-upstream.ps1

# 2. 构建驱动
powershell -File native/windows/sysvad-driver/scripts/build-driver.ps1

# 3. 启用测试签名并重启
powershell -File native/windows/sysvad-driver/scripts/enable-testsigning.ps1

# 4. 安装驱动
powershell -File native/windows/sysvad-driver/scripts/install-driver.ps1
```

## Task 1 的通过标准

1. `native/windows/sysvad-driver/sysvad.sln` 存在
2. `native/windows/sysvad-driver/EndpointsCommon/minwavert.cpp` 存在
3. `native/windows/sysvad-driver/TabletAudioSample/ComponentizedAudioSample.inx` 存在
4. `native/wil/include` 存在
5. Windows 机器上 `build-driver.ps1` 能成功生成 `.sys/.inf/.cat` 产物
6. Windows 机器上 `install-driver.ps1` 能完成驱动安装与枚举

## 已知限制

- 当前所有验证仍停留在 Linux 下的文件级和语法级准备，**没有完成真正的 Windows 驱动构建验证**
- 一期仅做本机开发验证，不做正式签名和公开分发
- 后续裁剪双端点前，必须先通过 Task 1 闸门

## 参考资料

- [微软 SysVAD 样例](https://github.com/microsoft/Windows-driver-samples/tree/main/audio/sysvad)
- [WIL 仓库](https://github.com/microsoft/wil)
- [WDK 文档](https://learn.microsoft.com/zh-cn/windows-hardware/drivers/)
