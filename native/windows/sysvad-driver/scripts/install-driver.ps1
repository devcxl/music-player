# install-driver.ps1 - 安装 SysVAD 虚拟音频驱动
# 必须在 Windows 环境中以管理员权限执行
# 当前仓库在 Linux 管理，此脚本仅供在 Windows 机器上运行

param(
    [string]$InfPath = "$PSScriptRoot\..\build-output",
    [string]$HardwareId = "Root\sysvad_ComponentizedAudioSample"
)

$ErrorActionPreference = "Stop"

function Write-Step($message) {
    Write-Host "[安装驱动] $message" -ForegroundColor Cyan
}

function Write-Fail($message) {
    Write-Host "[错误] $message" -ForegroundColor Red
    exit 1
}

function Write-Warn($message) {
    Write-Host "[警告] $message" -ForegroundColor Yellow
}

Write-Step "===== SysVAD 虚拟音频驱动安装脚本 ====="

Write-Step "检查执行权限..."
$currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Fail "此脚本必须以管理员权限运行。请右键选择 '以管理员身份运行' PowerShell"
}

Write-Step "检查测试签名是否已启用（重启后生效）..."
$testSigning = bcdedit /enum | Select-String -Pattern "testsigning"
if (-not $testSigning) {
    Write-Warn "测试签名可能未启用。驱动可能无法加载。"
    Write-Host "请先运行 enable-testsigning.ps1 并重启" -ForegroundColor Yellow
}

Write-Step "查找驱动 INF 文件..."
if (-not (Test-Path $InfPath)) {
    Write-Fail "构建输出目录不存在: $InfPath
请先运行 build-driver.ps1 生成驱动文件"
}
$infFiles = Get-ChildItem -Path $InfPath -Filter "*.inf" -Recurse
if (-not $infFiles) {
    Write-Fail "在 $InfPath 中未找到 .inf 文件。请确认构建成功"
}
$targetInf = $infFiles | Select-Object -First 1
Write-Step "找到 INF 文件: $($targetInf.FullName)"

Write-Step "检查驱动签名状态..."
$signatures = Get-AuthenticodeSignature -FilePath $targetInf.FullName -ErrorAction SilentlyContinue
if ($signatures.Status -ne "Valid") {
    Write-Warn "INF 文件签名状态: $($signatures.Status)"
    Write-Host "这在测试签名模式下是正常的（如果测试签名已启用并生效）" -ForegroundColor Yellow
}

Write-Step "安装驱动..."
try {
    $pnputilOutput = & pnputil /add-driver $targetInf.FullName /install
    if ($LASTEXITCODE -ne 0) {
        Write-Warn "pnputil 返回码: $LASTEXITCODE"
        Write-Warn "输出: $pnputilOutput"
    }
} catch {
    Write-Warn "pnputil 安装遇到问题: $_"
    Write-Host "尝试使用 DISM 或手动安装..." -ForegroundColor Yellow
}

Write-Step "等待驱动设备枚举..."
Start-Sleep -Seconds 3

Write-Step "验证驱动安装状态..."
$pnpDevices = Get-PnpDevice | Where-Object { $_.FriendlyName -like "*SYSVAD*" -or $_.InstanceId -like "*$HardwareId*" }
if ($pnpDevices) {
    Write-Step "===== 驱动安装成功 ====="
    $pnpDevices | Format-Table -AutoSize
} else {
    Write-Warn "未在 PnP 设备中找到 SysVAD 驱动"
    Write-Host "可能原因:" -ForegroundColor Yellow
    Write-Host "  1. 测试签名未启用或未重启" -ForegroundColor Yellow
    Write-Host "  2. 驱动硬件 ID 不匹配" -ForegroundColor Yellow
    Write-Host "  3. 需要手动通过设备管理器安装" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "手动安装步骤:" -ForegroundColor Cyan
    Write-Host "  1. 打开 '设备管理器'" -ForegroundColor Cyan
    Write-Host "  2. 右键点击空白处 -> '添加过时硬件'" -ForegroundColor Cyan
    Write-Host "  3. 选择 '从磁盘安装'，浏览到 INF 文件位置" -ForegroundColor Cyan
    Write-Host "  4. 如果提示签名问题，选择 '仍然继续'" -ForegroundColor Cyan
}

Write-Step "===== 安装脚本执行完毕 ====="
Write-Host ""
Write-Host "后续步骤:" -ForegroundColor Yellow
Write-Host "  1. 打开 Windows 声音设置，检查是否出现 SysVAD 虚拟设备" -ForegroundColor Yellow
Write-Host "  2. 将 Virtual Speaker 设为默认播放设备" -ForegroundColor Yellow
Write-Host "  3. 播放音频测试虚拟设备是否工作" -ForegroundColor Yellow
