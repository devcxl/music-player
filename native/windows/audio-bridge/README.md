# Audio Bridge 骨架

本目录存放 Windows 用户态音频桥接服务。

当前阶段只提供一个**可编译的骨架**，用于固定后续实现边界：

- 进程入口 `main.cpp`
- 应用协调类 `BridgeApp`
- 命名管道占位类 `NamedPipeServer`
- 设备监控占位类 `DeviceMonitor`
- WASAPI 采集与渲染占位类

## 当前限制

- 还没有真实的命名管道通信
- 还没有真实的 WASAPI 采集与渲染
- 还没有设备热插拔处理逻辑
- 这里只保证骨架结构清晰，便于后续在 Windows 机器上补实现

## Linux 下可做的验证

本骨架避免直接依赖 Windows 头文件，因此可以在当前 Linux 环境完成语法级构建验证：

```bash
cmake -S native/windows/audio-bridge -B native/windows/audio-bridge/build
cmake --build native/windows/audio-bridge/build
```

这只能证明骨架结构和 C++ 语法没有问题，不能证明 Windows 音频功能可用。

## Windows 下后续要补的内容

1. 命名管道请求与响应协议
2. `IMMDeviceEnumerator` 设备枚举
3. `IAudioClient` 共享模式采集与渲染
4. 真实设备切换与自动恢复
