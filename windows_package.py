from __future__ import annotations

import argparse
import shutil
from pathlib import Path


PACKAGE_NAME = "MusicPlayer-windows-test-package"


def ensure_exists(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Required path not found: {path}")


def write_install_guide(package_dir: Path) -> None:
    content = """# Windows 测试包使用说明

## 包内容

- `MusicPlayer.exe`：主程序
- `audio-bridge.exe`：音频桥接程序
- `native/windows/`：SysVAD 驱动源码、PowerShell 脚本与原生组件说明
- `native/wil/`：SysVAD 构建依赖的 WIL 头文件

## 建议执行顺序

1. 先运行 `MusicPlayer.exe`，确认应用能启动。
2. 以管理员身份打开 PowerShell，并切到本包根目录。
3. 依次执行：

```powershell
powershell -File native/windows/sysvad-driver/scripts/build-driver.ps1
powershell -File native/windows/sysvad-driver/scripts/enable-testsigning.ps1
# 重启 Windows
powershell -File native/windows/sysvad-driver/scripts/install-driver.ps1
```

4. 安装完成后，在声音设置中确认虚拟设备已枚举。

## 说明

- 当前驱动构建和安装仍然必须在 Windows + Visual Studio + WDK 环境完成。
- 如果缺少 WDK、管理员权限或测试签名未启用，脚本会直接报错并停止。
"""
    (package_dir / "INSTALL-WINDOWS.md").write_text(content, encoding="utf-8")


def copy_tree(source: Path, destination: Path) -> None:
    shutil.copytree(
        source,
        destination,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("build", "build-output", "__pycache__"),
    )


def build_windows_test_package(
    *,
    project_root: Path,
    app_executable: Path,
    bridge_executable: Path | None,
    output_dir: Path,
) -> tuple[Path, Path]:
    project_root = project_root.resolve()
    app_executable = app_executable.resolve()
    output_dir = output_dir.resolve()

    ensure_exists(app_executable)

    native_windows_dir = project_root / "native" / "windows"
    native_wil_dir = project_root / "native" / "wil"
    ensure_exists(native_windows_dir)
    ensure_exists(native_wil_dir)

    package_dir = output_dir / PACKAGE_NAME
    if package_dir.exists():
        shutil.rmtree(package_dir)

    package_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(app_executable, package_dir / "MusicPlayer.exe")

    if bridge_executable is not None:
        bridge_executable = bridge_executable.resolve()
        ensure_exists(bridge_executable)
        shutil.copy2(bridge_executable, package_dir / "audio-bridge.exe")

    copy_tree(native_windows_dir, package_dir / "native" / "windows")
    copy_tree(native_wil_dir, package_dir / "native" / "wil")
    write_install_guide(package_dir)

    archive_base = output_dir / PACKAGE_NAME
    archive_path = Path(
        shutil.make_archive(
            str(archive_base),
            "zip",
            root_dir=output_dir,
            base_dir=PACKAGE_NAME,
        )
    )
    return package_dir, archive_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="组装 Windows 测试包")
    parser.add_argument("--project-root", default=".", help="仓库根目录")
    parser.add_argument("--app-executable", required=True, help="MusicPlayer.exe 路径")
    parser.add_argument("--bridge-executable", help="audio-bridge.exe 路径")
    parser.add_argument("--output-dir", required=True, help="输出目录")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    package_dir, archive_path = build_windows_test_package(
        project_root=Path(args.project_root),
        app_executable=Path(args.app_executable),
        bridge_executable=Path(args.bridge_executable)
        if args.bridge_executable
        else None,
        output_dir=Path(args.output_dir),
    )
    print(f"Package directory: {package_dir}")
    print(f"Archive path: {archive_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
