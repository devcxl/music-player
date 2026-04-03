# enable-testsigning.ps1 - 启用 Windows 测试签名模式
# 必须在 Windows 环境中以管理员权限执行
# 当前仓库在 Linux 管理，此脚本仅供在 Windows 机器上运行

$ErrorActionPreference = "Stop"

function Write-Step($message) {
    Write-Host "[测试签名] $message" -ForegroundColor Cyan
}

function Write-Fail($message) {
    Write-Host "[错误] $message" -ForegroundColor Red
    exit 1
}

function Write-Warn($message) {
    Write-Host "[警告] $message" -ForegroundColor Yellow
}

Write-Step "===== 启用 Windows 测试签名模式 ====="

Write-Step "检查执行权限..."
$currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Fail "此脚本必须以管理员权限运行。请右键选择 '以管理员身份运行' PowerShell"
}

Write-Step "检查当前测试签名状态..."
$testSigning = bcdedit /enum | Select-String -Pattern "testsigning"
if ($testSigning) {
    Write-Step "测试签名已启用: $testSigning"
} else {
    Write-Step "测试签名未启用，正在启用..."
    bcdedit /set testsigning on
    if ($LASTEXITCODE -ne 0) {
        Write-Fail "启用测试签名失败。错误码: $LASTEXITCODE"
    }
    Write-Warn "测试签名已启用，但需要重启才能生效"
}

Write-Step "检查 Secure Boot 状态..."
$secureBoot = Confirm-SecureBootUEFI -ErrorAction SilentlyContinue
if ($secureBoot -eq $true) {
    Write-Warn "Secure Boot 已启用。测试签名驱动可能无法在 Secure Boot 开启时加载"
    Write-Host "如果驱动加载失败，请尝试:" -ForegroundColor Yellow
    Write-Host "  1. 重启进入 BIOS/UEFI 设置" -ForegroundColor Yellow
    Write-Host "  2. 禁用 Secure Boot" -ForegroundColor Yellow
    Write-Host "  3. 或使用正式代码签名" -ForegroundColor Yellow
} else {
    Write-Step "Secure Boot 未启用或不可用，测试签名驱动应该可以正常加载"
}

Write-Step "===== 操作完成 ====="
Write-Host ""
Write-Host "重要提示:" -ForegroundColor Yellow
Write-Host "  - 测试签名已启用，但需要重启后生效"
Write-Host "  - 重启后，驱动才能正常加载"
Write-Host "  - 这是开发阶段的临时方案，不要用于生产环境"
Write-Host ""
Write-Host "重启命令: Restart-Computer" -ForegroundColor Cyan
