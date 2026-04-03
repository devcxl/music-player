#include "named_pipe_server.h"

NamedPipeServer::NamedPipeServer(std::string pipe_name)
    : pipe_name_(std::move(pipe_name)) {}

const std::string& NamedPipeServer::pipe_name() const {
    return pipe_name_;
}

std::string NamedPipeServer::describe() const {
    return pipe_name_ + " (未接入真实命名管道)";
}
