# uninstall-driver.ps1 - 卸载 SysVAD 虚拟音频驱动
# 必须在 Windows 环境中以管理员权限执行
# 当前仓库在 Linux 管理，此脚本仅供在 Windows 机器上运行

param(
    [switch]$Force,
    [string]$HardwareId = "STW\SysVAD"
)

$ErrorActionPreference = "Stop"

function Write-Step($message) {
    Write-Host "[卸载驱动] $message" -ForegroundColor Cyan
}

function Write-Fail($message) {
    Write-Host "[错误] $message" -ForegroundColor Red
    exit 1
}

function Write-Warn($message) {
    Write-Host "[警告] $message" -ForegroundColor Yellow
}

Write-Step "===== SysVAD 虚拟音频驱动卸载脚本 ====="

Write-Step "检查执行权限..."
$currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Fail "此脚本必须以管理员权限运行。请右键选择 '以管理员身份运行' PowerShell"
}

Write-Step "检查当前是否已安装 SysVAD 驱动..."
$existingDevices = Get-PnpDevice | Where-Object { 
    $_.FriendlyName -like "*SysVAD*" -or 
    $_.FriendlyName -like "*Virtual Speaker*" -or 
    $_.FriendlyName -like "*Virtual Capture*" -or
    $_.InstanceId -like "*$HardwareId*" 
}

if (-not $existingDevices) {
    Write-Warn "未找到已安装的 SysVAD 相关设备。驱动可能未安装或已被移除"
    Write-Step "使用 pnputil 尝试移除驱动包..."
    $driverPackages = & pnputil /enum-drivers | Select-String -Pattern "SysVAD"
    if ($driverPackages) {
        Write-Step "找到 SysVAD 驱动包，尝试移除..."
        $driverPackages | ForEach-Object {
            $line = $_.ToString()
            if ($line -match "Driver Package Name:\s*(.+)") {
                $driverName = $matches[1].Trim()
                Write-Step "移除驱动包: $driverName"
                & pnputil /delete-driver $driverName /uninstall
            }
        }
    } else {
        Write-Step "未找到 SysVAD 驱动包，无需卸载"
    }
    exit 0
}

Write-Step "已安装的 SysVAD 设备:"
$existingDevices | Format-Table -AutoSize

if (-not $Force) {
    $confirmation = Read-Host "确认卸载以上驱动设备？(y/N)"
    if ($confirmation -ne "y" -and $confirmation -ne "Y") {
        Write-Step "用户取消操作"
        exit 0
    }
}

Write-Step "停止相关音频服务以避免占用..."
$audioServices = @("AudioSrv", "Audiosrv", "bthaupdater")
foreach ($service in $audioServices) {
    $svc = Get-Service -Name $service -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -eq "Running") {
        Write-Step "停止服务: $service"
        Stop-Service -Name $service -Force -ErrorAction SilentlyContinue
    }
}

Write-Step "使用 pnputil 移除驱动..."
$removed = $false
foreach ($device in $existingDevices) {
    $deviceInstanceId = $device.InstanceId
    Write-Step "尝试移除设备: $($device.FriendlyName) ($deviceInstanceId)"
    try {
        & pnputil /remove-device $deviceInstanceId /silent 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $removed = $true
        }
    } catch {
        Write-Warn "pnputil 移除失败: $_"
    }
}

if (-not $removed) {
    Write-Warn "自动移除失败，尝试使用 inf 文件卸载..."
    $infPath = "$PSScriptRoot\..\build-output"
    $infFiles = Get-ChildItem -Path $InfPath -Filter "*.inf" -Recurse -ErrorAction SilentlyContinue
    if ($infFiles) {
        $targetInf = $infFiles | Select-Object -First 1
        Write-Step "使用 inf 文件卸载: $($targetInf.FullName)"
        & pnputil /delete-driver $targetInf.FullName /uninstall /force 2>&1 | Out-Null
    }
}

Write-Step "等待系统更新设备列表..."
Start-Sleep -Seconds 2

Write-Step "验证卸载结果..."
$remainingDevices = Get-PnpDevice | Where-Object { 
    $_.FriendlyName -like "*SysVAD*" -or 
    $_.FriendlyName -like "*Virtual Speaker*" -or 
    $_.FriendlyName -like "*Virtual Capture*" -or
    $_.InstanceId -like "*$HardwareId*" 
}

if ($remainingDevices) {
    Write-Warn "仍有以下 SysVAD 设备存在:"
    $remainingDevices | Format-Table -AutoSize
    Write-Host ""
    Write-Host "手动清理步骤:" -ForegroundColor Yellow
    Write-Host "  1. 打开 '设备管理器'" -ForegroundColor Yellow
    Write-Host "  2. 启用 '显示隐藏的设备'" -ForegroundColor Yellow
    Write-Host "  3. 找到 'SysVAD' 相关设备，右键 '卸载设备'" -ForegroundColor Yellow
    Write-Host "  4. 在 '系统设备' 中找到驱动包，右键 '卸载'" -ForegroundColor Yellow
} else {
    Write-Step "===== 驱动卸载成功 ====="
    Write-Step "所有 SysVAD 虚拟音频设备已被移除"
}

Write-Step "===== 卸载脚本执行完毕 ====="
Write-Host ""
Write-Host "提示:" -ForegroundColor Yellow
Write-Host "  - 如果需要重新安装，请运行 build-driver.ps1 然后 install-driver.ps1" -ForegroundColor Yellow
Write-Host "  - 驱动包文件仍保留在 build-output 目录中" -ForegroundColor Yellow
