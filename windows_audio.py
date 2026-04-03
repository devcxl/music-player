import platform


def is_supported() -> bool:
    return platform.system() == "Windows"


SUPPORTED_COMMANDS = ["status", "start", "stop", "set-output-device"]
REQUIRED_PARAMS = {"set-output-device": ["device_id"]}


def build_command_payload(command: str, **kwargs) -> str:
    if command not in SUPPORTED_COMMANDS:
        raise ValueError(f"Unknown command: {command}")

    for required_param in REQUIRED_PARAMS.get(command, []):
        if required_param not in kwargs:
            raise ValueError(f"Missing required parameter: {required_param}")

    payload = {"command": command}
    if "device_id" in kwargs:
        payload["device_id"] = kwargs["device_id"]

    import json

    return json.dumps(payload)
