# SysVAD Virtual Output Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 Windows 下基于 SysVAD 构建一个虚拟 `render/capture` 设备对，使系统音频既能转发到真实扬声器，也能通过虚拟采集端提供给其他程序读取。

**Architecture:** 驱动层只负责端点、共享环形缓冲区和 render 到 capture 的镜像；桥接层使用 C++ 和 WASAPI 从虚拟采集端读流并输出到真实设备；Python 只保留 UI 与控制职责，通过命名管道管理桥接进程。

**Tech Stack:** Windows WDK、Visual Studio 2022、SysVAD、C++17、WASAPI、PowerShell、Python 3.13、PyQt5、pytest、ruff

---

## 文件结构

- Create: `native/windows/README.md`
- Create: `native/windows/sysvad-driver/README.md`
- Create: `native/windows/sysvad-driver/scripts/build-driver.ps1`
- Create: `native/windows/sysvad-driver/scripts/enable-testsigning.ps1`
- Create: `native/windows/sysvad-driver/scripts/install-driver.ps1`
- Create: `native/windows/sysvad-driver/scripts/uninstall-driver.ps1`
- Create: `native/windows/sysvad-driver/EndpointsCommon/virtualaudiobuffer.h`
- Create: `native/windows/sysvad-driver/EndpointsCommon/virtualaudiobuffer.cpp`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/minwavert.cpp`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/minwavert.h`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/minwavertstream.cpp`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/minwavertstream.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualspeakertopo.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualspeakertoptable.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualspeakerwavtable.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualcapturetopo.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualcapturetoptable.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualcapturewavtable.h`
- Modify: `native/windows/sysvad-driver/TabletAudioSample/minipairs.h`
- Modify: `native/windows/sysvad-driver/TabletAudioSample/ComponentizedAudioSample.inx`
- Create: `native/windows/audio-bridge/CMakeLists.txt`
- Create: `native/windows/audio-bridge/src/main.cpp`
- Create: `native/windows/audio-bridge/src/bridge_app.h`
- Create: `native/windows/audio-bridge/src/bridge_app.cpp`
- Create: `native/windows/audio-bridge/src/wasapi_capture.h`
- Create: `native/windows/audio-bridge/src/wasapi_capture.cpp`
- Create: `native/windows/audio-bridge/src/wasapi_render.h`
- Create: `native/windows/audio-bridge/src/wasapi_render.cpp`
- Create: `native/windows/audio-bridge/src/device_monitor.h`
- Create: `native/windows/audio-bridge/src/device_monitor.cpp`
- Create: `native/windows/audio-bridge/src/named_pipe_server.h`
- Create: `native/windows/audio-bridge/src/named_pipe_server.cpp`
- Create: `windows_audio.py`
- Modify: `main.py`
- Modify: `constants.py`
- Create: `tests/test_windows_audio_controller.py`
- Modify: `README.md`

## 执行约束

- 驱动侧不伪造单元测试，采用可重复的安装、枚举、断点和端到端验证。
- Python 控制层采用测试先行。
- IPC 固定为命名管道 `\\.\pipe\MusicPlayerAudioBridge`。
- 第一阶段格式策略固定为 `48kHz / stereo`；真实设备不兼容时，桥接层必须显式报错。
- 原生驱动与桥接工程在本机 Windows 环境构建验证，不纳入当前 Linux CI。
- 一期仅允许本机开发验证；任何重新分发前必须单独复核 SysVAD 样例许可、驱动签名和安装策略。

### Task 1: 驱动可行性闸门

**Files:**
- Create: `native/windows/README.md`
- Create: `native/windows/sysvad-driver/README.md`
- Create: `native/windows/sysvad-driver/scripts/build-driver.ps1`
- Create: `native/windows/sysvad-driver/scripts/enable-testsigning.ps1`
- Create: `native/windows/sysvad-driver/scripts/install-driver.ps1`
- Create: `native/windows/sysvad-driver/scripts/uninstall-driver.ps1`

- [ ] 先写环境准备文档，明确 WDK、Visual Studio、测试签名和本机验证限制
- [ ] 引入微软 `audio/sysvad` 最小必需目录到 `native/windows/sysvad-driver/`
- [ ] 编写构建、安装、卸载和测试签名脚本
- [ ] 在不改驱动逻辑的前提下先验证样例能构建和安装
- [ ] 运行以下命令并记录结果

```powershell
powershell -File native/windows/sysvad-driver/scripts/build-driver.ps1
powershell -File native/windows/sysvad-driver/scripts/enable-testsigning.ps1
powershell -File native/windows/sysvad-driver/scripts/install-driver.ps1
```

Expected: 生成 `.sys/.inf/.cat` 产物，并能在设备管理器中看到 SysVAD 样例设备。

### Task 2: 裁剪为最小双端点驱动

**Files:**
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualspeakertopo.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualspeakertoptable.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualspeakerwavtable.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualcapturetopo.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualcapturetoptable.h`
- Create: `native/windows/sysvad-driver/TabletAudioSample/virtualcapturewavtable.h`
- Modify: `native/windows/sysvad-driver/TabletAudioSample/minipairs.h`
- Modify: `native/windows/sysvad-driver/TabletAudioSample/ComponentizedAudioSample.inx`

- [ ] 以 speaker 和 mic in 端点为模板复制出 `Virtual Speaker` 与 `Virtual Capture`
- [ ] 在 `minipairs.h` 中只注册这两个端点
- [ ] 修改硬件 ID、接口名和友好名
- [ ] 固定一期端点格式为 `48kHz stereo`
- [ ] 重新构建并安装驱动
- [ ] 使用 PowerShell 或 `devcon status` 明确验证两个端点同时被成功枚举

```powershell
Get-PnpDevice | Where-Object { $_.FriendlyName -like "*Virtual Speaker*" -or $_.FriendlyName -like "*Virtual Capture*" }
```

Expected: 声音设置中只出现 `Virtual Speaker` 与 `Virtual Capture` 两个目标端点。

### Task 3: 实现驱动内镜像缓冲区

**Files:**
- Create: `native/windows/sysvad-driver/EndpointsCommon/virtualaudiobuffer.h`
- Create: `native/windows/sysvad-driver/EndpointsCommon/virtualaudiobuffer.cpp`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/minwavert.cpp`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/minwavert.h`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/minwavertstream.cpp`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/minwavertstream.h`

- [ ] 提取共享环形缓冲区模块，独立维护读写游标和统计
- [ ] 在 render 写路径把数据落入共享缓冲区
- [ ] 在 capture 读路径移除正弦波逻辑，改为从共享缓冲区读取
- [ ] 保留必要的调试日志和状态计数
- [ ] 使用 WinDbg 断点验证关键调用链

```text
bm tabletaudiosample!CMiniportWaveRT::NewStream
bm tabletaudiosample!CMiniportWaveRTStream::SetWritePacket
bm tabletaudiosample!CMiniportWaveRTStream::GetReadPacket
```

Expected: 播放系统音频时命中 `NewStream` 与 `SetWritePacket`；打开录音客户端时命中 `GetReadPacket`；capture 读游标持续前进，录到的不是测试正弦波。

### Task 4: 实现桥接进程与 IPC

**Files:**
- Create: `native/windows/audio-bridge/CMakeLists.txt`
- Create: `native/windows/audio-bridge/src/main.cpp`
- Create: `native/windows/audio-bridge/src/bridge_app.h`
- Create: `native/windows/audio-bridge/src/bridge_app.cpp`
- Create: `native/windows/audio-bridge/src/named_pipe_server.h`
- Create: `native/windows/audio-bridge/src/named_pipe_server.cpp`
- Create: `native/windows/audio-bridge/src/device_monitor.h`
- Create: `native/windows/audio-bridge/src/device_monitor.cpp`

- [ ] 定义命名管道协议：`status`、`start`、`stop`、`set-output-device`、`reload`
- [ ] 先实现后台进程和空跑命令链路
- [ ] 增加真实设备枚举与热插拔监听

Expected: 进程能启动，能列出设备并响应命令。

### Task 5: 打通 WASAPI 桥接

**Files:**
- Create: `native/windows/audio-bridge/src/wasapi_capture.h`
- Create: `native/windows/audio-bridge/src/wasapi_capture.cpp`
- Create: `native/windows/audio-bridge/src/wasapi_render.h`
- Create: `native/windows/audio-bridge/src/wasapi_render.cpp`
- Modify: `native/windows/audio-bridge/src/bridge_app.cpp`

- [ ] 从 `Virtual Capture` 读取共享模式音频
- [ ] 向用户指定的真实设备写共享模式音频
- [ ] 先尝试 `48kHz stereo`，失败时调用 `IsFormatSupported`
- [ ] 协商失败必须显式返回错误
- [ ] 用系统提示音和第三方录音程序做双向端到端验证
- [ ] 人工构造一个不兼容格式或禁用设备场景，确认错误会从桥接层传回控制层

Expected: 真实扬声器能听到声音，Audacity 或 OBS 能录到同一份流。

### Task 6: 稳定性与恢复

**Files:**
- Modify: `native/windows/audio-bridge/src/bridge_app.cpp`
- Modify: `native/windows/audio-bridge/src/device_monitor.cpp`
- Modify: `native/windows/sysvad-driver/EndpointsCommon/virtualaudiobuffer.cpp`

- [ ] 记录缓冲区水位、underrun、overrun 与最近恢复时间
- [ ] 处理真实设备切换和禁用后的自动重连
- [ ] 做 30 分钟连续播放验证
- [ ] 覆盖拔插耳机、禁用输出设备、恢复设备三种场景
- [ ] 额外验证两个客户端同时打开 `Virtual Capture` 时的行为，并明确记录系统限制或兼容结果

Expected: 30 分钟验证内 `underrun + overrun <= 3`，单次恢复时间 `<= 3 秒`，桥接服务能自动恢复，没有持续性爆音或静音。

### Task 7: 接入 Python 控制层

**Files:**
- Create: `windows_audio.py`
- Modify: `main.py`
- Modify: `constants.py`
- Create: `tests/test_windows_audio_controller.py`

- [ ] 先写 Python 控制层失败测试
- [ ] 实现驱动检测、桥接进程控制、设备查询与命令发送
- [ ] 在 `main.py` 中接入 Windows 专属虚拟输出入口
- [ ] 保留非 Windows 的旧路径作为回退

```bash
pytest tests/test_headless_import.py tests/test_windows_audio_controller.py -v
ruff check main.py windows_audio.py tests/test_windows_audio_controller.py
```

Expected: 控制层命令组装正确，非 Windows 导入不崩。

### Task 8: 文档与人工验收手册

**Files:**
- Create: `native/windows/README.md`
- Modify: `README.md`

- [ ] 记录 WDK、Visual Studio 与测试签名要求
- [ ] 记录驱动构建、安装、卸载和桥接启动命令
- [ ] 记录一期限制和人工验收步骤

## 风险与测试映射

- `SysVAD 工程化失败`
  - 通过 Task 1 闸门阻断后续实施。
- `capture 仍输出正弦波`
  - 通过 Task 3 的 Audacity 或 OBS 录制验证。
- `真实设备格式不兼容`
  - 通过 Task 5 的 `IsFormatSupported` 回退与显式报错验证。
- `长时间运行漂移或爆音`
  - 通过 Task 6 的 30 分钟连续播放与缓冲统计验证。
- `Windows 原生逻辑破坏现有 Python 结构`
  - 通过 Task 7 的 headless import 与控制层测试验证。
