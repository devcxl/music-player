cmake_minimum_required(VERSION 3.20)

project(audio_bridge LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(audio-bridge
    src/main.cpp
    src/bridge_app.cpp
    src/named_pipe_server.cpp
    src/device_monitor.cpp
    src/wasapi_capture.cpp
    src/wasapi_render.cpp
)

target_include_directories(audio-bridge PRIVATE src)
