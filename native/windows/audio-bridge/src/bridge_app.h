#pragma once

#include <string>

#include "device_monitor.h"
#include "named_pipe_server.h"
#include "wasapi_capture.h"
#include "wasapi_render.h"

struct BridgeOptions {
    std::string pipe_name = R"(\\.\pipe\MusicPlayerAudioBridge)";
    bool show_status = false;
};

class BridgeApp {
public:
    explicit BridgeApp(BridgeOptions options);

    int run() const;

private:
    std::string build_status_report() const;

    BridgeOptions options_;
    NamedPipeServer pipe_server_;
    DeviceMonitor device_monitor_;
    WasapiCapture capture_;
    WasapiRender render_;
};
