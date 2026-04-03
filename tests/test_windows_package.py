from pathlib import Path

import pytest

import windows_package


def create_file(path: Path, content: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_build_windows_test_package_creates_bundle_and_archive(tmp_path: Path):
    project_root = tmp_path / "project"
    app_executable = project_root / "dist" / "MusicPlayer.exe"
    bridge_executable = (
        project_root
        / "native"
        / "windows"
        / "audio-bridge"
        / "build"
        / "Release"
        / "audio-bridge.exe"
    )

    create_file(app_executable, "app")
    create_file(bridge_executable, "bridge")
    create_file(project_root / "native" / "windows" / "README.md", "windows docs")
    create_file(
        project_root
        / "native"
        / "windows"
        / "sysvad-driver"
        / "scripts"
        / "build-driver.ps1",
        "Write-Host 'build'",
    )
    create_file(
        project_root / "native" / "wil" / "include" / "wil" / "resource.h",
        "#pragma once",
    )

    package_dir, archive_path = windows_package.build_windows_test_package(
        project_root=project_root,
        app_executable=app_executable,
        bridge_executable=bridge_executable,
        output_dir=project_root / "artifacts",
    )

    assert (package_dir / "MusicPlayer.exe").is_file()
    assert (package_dir / "audio-bridge.exe").is_file()
    assert (package_dir / "native" / "windows" / "README.md").is_file()
    assert (
        package_dir
        / "native"
        / "windows"
        / "sysvad-driver"
        / "scripts"
        / "build-driver.ps1"
    ).is_file()
    assert (package_dir / "native" / "wil" / "include" / "wil" / "resource.h").is_file()

    install_guide = (package_dir / "INSTALL-WINDOWS.md").read_text(encoding="utf-8")
    assert "build-driver.ps1" in install_guide
    assert "enable-testsigning.ps1" in install_guide
    assert archive_path.is_file()
    assert archive_path.name == "MusicPlayer-windows-test-package.zip"


def test_build_windows_test_package_requires_app_executable(tmp_path: Path):
    project_root = tmp_path / "project"
    create_file(project_root / "native" / "windows" / "README.md", "windows docs")
    create_file(
        project_root / "native" / "wil" / "include" / "wil" / "resource.h",
        "#pragma once",
    )

    with pytest.raises(FileNotFoundError, match="MusicPlayer.exe"):
        windows_package.build_windows_test_package(
            project_root=project_root,
            app_executable=project_root / "dist" / "MusicPlayer.exe",
            bridge_executable=None,
            output_dir=project_root / "artifacts",
        )
