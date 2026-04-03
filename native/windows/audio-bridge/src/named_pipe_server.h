#pragma once

#include <string>

class NamedPipeServer {
public:
    explicit NamedPipeServer(std::string pipe_name);

    const std::string& pipe_name() const;
    std::string describe() const;

private:
    std::string pipe_name_;
};
