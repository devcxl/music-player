#include "bridge_app.h"

#include <iostream>
#include <sstream>

BridgeApp::BridgeApp(BridgeOptions options)
    : options_(std::move(options)),
      pipe_server_(options_.pipe_name),
      device_monitor_(),
      capture_(),
      render_() {}

int BridgeApp::run() const {
    if (options_.show_status) {
        std::cout << build_status_report() << std::endl;
        return 0;
    }

    std::cout << "audio-bridge 骨架已启动，但真实桥接逻辑尚未实现。" << std::endl;
    std::cout << build_status_report() << std::endl;
    return 0;
}

std::string BridgeApp::build_status_report() const {
    std::ostringstream stream;
    stream << "状态: scaffold\n";
    stream << "命名管道: " << pipe_server_.describe() << '\n';
    stream << "设备监控: " << device_monitor_.describe() << '\n';
    stream << "采集器: " << capture_.describe() << '\n';
    stream << "渲染器: " << render_.describe();
    return stream.str();
}
