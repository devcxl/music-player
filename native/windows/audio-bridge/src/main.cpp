#include <iostream>
#include <string>

#include "bridge_app.h"

namespace {

BridgeOptions parse_args(int argc, char* argv[]) {
    BridgeOptions options;

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        if (arg == "--status") {
            options.show_status = true;
            continue;
        }

        if (arg == "--pipe") {
            if (i + 1 >= argc) {
                throw std::runtime_error("--pipe 需要一个管道名称参数");
            }
            options.pipe_name = argv[++i];
            continue;
        }

        throw std::runtime_error("未知参数: " + arg);
    }

    return options;
}

}  // namespace

int main(int argc, char* argv[]) {
    try {
        const BridgeOptions options = parse_args(argc, argv);
        BridgeApp app(options);
        return app.run();
    } catch (const std::exception& error) {
        std::cerr << "audio-bridge 启动失败: " << error.what() << std::endl;
        return 1;
    }
}
