import json
import platform
from unittest.mock import patch

import pytest


class TestIsSupported:
    def test_is_supported_returns_false_on_non_windows(self):
        with patch.object(platform, "system", return_value="Linux"):
            import windows_audio

            import importlib

            importlib.reload(windows_audio)

            assert windows_audio.is_supported() is False

    def test_is_supported_returns_true_on_windows(self):
        with patch.object(platform, "system", return_value="Windows"):
            import windows_audio

            import importlib

            importlib.reload(windows_audio)

            assert windows_audio.is_supported() is True


class TestBuildCommandPayload:
    def test_build_status_command_returns_json_payload(self):
        import windows_audio

        payload = windows_audio.build_command_payload("status")
        parsed = json.loads(payload)
        assert parsed == {"command": "status"}

    def test_build_set_output_device_command_with_device_id(self):
        import windows_audio

        payload = windows_audio.build_command_payload(
            "set-output-device", device_id="test-device-123"
        )
        parsed = json.loads(payload)
        assert parsed == {
            "command": "set-output-device",
            "device_id": "test-device-123",
        }

    def test_build_start_command(self):
        import windows_audio

        payload = windows_audio.build_command_payload("start")
        parsed = json.loads(payload)
        assert parsed == {"command": "start"}

    def test_build_stop_command(self):
        import windows_audio

        payload = windows_audio.build_command_payload("stop")
        parsed = json.loads(payload)
        assert parsed == {"command": "stop"}


class TestRequiredParameters:
    def test_set_output_device_raises_when_device_id_missing(self):
        import windows_audio

        with pytest.raises(ValueError, match="device_id"):
            windows_audio.build_command_payload("set-output-device")

    def test_unknown_command_raises_error(self):
        import windows_audio

        with pytest.raises(ValueError, match="Unknown command"):
            windows_audio.build_command_payload("invalid-command")
