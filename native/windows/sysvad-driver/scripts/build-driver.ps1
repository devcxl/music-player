# build-driver.ps1 - 构建 SysVAD 驱动
# 必须在 Windows + WDK + Visual Studio 2022 环境中执行
# 当前仓库在 Linux 管理，此脚本仅供在 Windows 机器上运行

param(
    [string]$Config = "Debug",
    [string]$Platform = "x64",
    [string]$OutputDir = "$PSScriptRoot\..\build-output"
)

$ErrorActionPreference = "Stop"

function Write-Step($message) {
    Write-Host "[构建] $message" -ForegroundColor Cyan
}

function Write-Fail($message) {
    Write-Host "[错误] $message" -ForegroundColor Red
    exit 1
}

Write-Step "===== SysVAD 驱动构建脚本 ====="
Write-Step "配置: $Config | 平台: $Platform"
Write-Step "输出目录: $OutputDir"

Write-Step "检查执行环境..."
if ($env:PROCESSOR_ARCHITECTURE -ne "AMD64" -and $env:PROCESSOR_ARCHITECTURE -ne "ARM64") {
    Write-Fail "此脚本只能在 x64 或 ARM64 架构的 Windows 上执行"
}
$vsRoot = "C:\Program Files (x86)\Microsoft Visual Studio\2022"
if (-not (Test-Path $vsRoot)) {
    Write-Fail "未找到 Visual Studio 2022。请确认已安装 VS2022 并启用了 '使用 C++ 的桌面开发' 工作负载"
}
$wdkIncludeRoot = "C:\Program Files (x86)\Windows Kits\10\Include"
$wdkInclude = Get-ChildItem -Path $wdkIncludeRoot -Directory -ErrorAction SilentlyContinue | Where-Object { Test-Path (Join-Path $_.FullName "wdf\kmdf") } | Select-Object -First 1
if (-not $wdkInclude) {
    Write-Fail "未找到 WDK。请确认已安装 Windows Driver Kit (WDK) 10.22621.0 或更新版本"
}

Write-Step "检查 SysVAD 源代码是否存在..."
$sysvadRoot = "$PSScriptRoot\.."
$tabletSample = "$sysvadRoot\TabletAudioSample"
$endpointsCommon = "$sysvadRoot\EndpointsCommon"
$wilInclude = Join-Path $sysvadRoot "..\..\wil\include"
if (-not (Test-Path "$tabletSample\minipairs.h")) {
    Write-Fail "未找到 SysVAD 样例源代码。请确认 'native/windows/sysvad-driver/TabletAudioSample' 目录存在且包含完整样例文件。
建议先运行 scripts\\sync-upstream.ps1 同步上游样例"
}
if (-not (Test-Path "$endpointsCommon\minwavert.cpp")) {
    Write-Fail "未找到 'EndpointsCommon\\minwavert.cpp'。请确认已同步完整的 SysVAD 样例公共代码"
}
if (-not (Test-Path "$tabletSample\ComponentizedAudioSample.inx")) {
    Write-Fail "未找到 'ComponentizedAudioSample.inx'。这是 SysVAD 驱动的关键描述文件"
}
if (-not (Test-Path $wilInclude)) {
    Write-Fail "未找到 WIL 头文件目录: $wilInclude
请先运行 scripts\\sync-upstream.ps1，同步 native\\wil\\include"
}

Write-Step "查找 Visual Studio 开发人员命令提示符..."
$vsDevCmd = Get-ChildItem -Path "C:\Program Files (x86)\Microsoft Visual Studio\2022" -Recurse -Filter "VsDevCmd.bat" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $vsDevCmd) {
    Write-Fail "未找到 VsDevCmd.bat。请确认 Visual Studio 2022 安装完整"
}

Write-Step "创建输出目录..."
New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null

Write-Step "使用 MSBuild 构建驱动..."
$msbuildPath = "C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe"
if (-not (Test-Path $msbuildPath)) {
    $msbuildPath = "C:\Program Files\Microsoft Visual Studio\2022\Professional\MSBuild\Current\Bin\MSBuild.exe"
}
if (-not (Test-Path $msbuildPath)) {
    $msbuildPath = "C:\Program Files\Microsoft Visual Studio\2022\Enterprise\MSBuild\Current\Bin\MSBuild.exe"
}
if (-not (Test-Path $msbuildPath)) {
    Write-Fail "未找到 MSBuild.exe。请确认 Visual Studio 2022 安装完整"
}

$solutionFile = "$sysvadRoot\sysvad.sln"
if (-not (Test-Path $solutionFile)) {
    Write-Fail "未找到 '$solutionFile'。请确认 SysVAD 解决方案文件存在"
}

$buildCmd = "& `"$($vsDevCmd.FullName)`" -arch=amd64 && msbuild `"$solutionFile`" /p:Configuration=`"$Config`" /p:Platform=`"$Platform`" /p:OutputPath=`"$OutputDir\`" /p:IntermediateOutputPath=`"$OutputDir\obj\`" /t:Build /m /clp:Summary"
Write-Step "执行构建命令..."
Invoke-Expression $buildCmd
if ($LASTEXITCODE -ne 0) {
    Write-Fail "驱动构建失败。错误码: $LASTEXITCODE
请检查:
1. WDK 是否正确安装并与 VS2022 集成
2. 源代码是否有语法错误
3. 磁盘空间是否充足"
}

Write-Step "检查构建产物..."
$sysFile = Get-ChildItem -Path $OutputDir -Filter "*.sys" -ErrorAction SilentlyContinue
$infFile = Get-ChildItem -Path $OutputDir -Filter "*.inf" -ErrorAction SilentlyContinue
$catFile = Get-ChildItem -Path $OutputDir -Filter "*.cat" -ErrorAction SilentlyContinue

if (-not $sysFile) {
    Write-Fail "构建未生成 .sys 文件。请检查构建输出"
}
if (-not $infFile) {
    Write-Fail "构建未生成 .inf 文件。请检查 inf 文件是否正确配置"
}
if (-not $catFile) {
    Write-Warning "未生成 .cat 文件。这可能是正常的（取决于 WDK 配置），但会导致驱动安装时需要禁用签名强制"
}

Write-Step "===== 构建成功 ====="
Write-Step "产物位置: $OutputDir"
Write-Host "  .sys: $($sysFile.Name)" -ForegroundColor Green
if ($infFile) { Write-Host "  .inf: $($infFile.Name)" -ForegroundColor Green }
if ($catFile) { Write-Host "  .cat: $($catFile.Name)" -ForegroundColor Green }

Write-Host ""
Write-Host "下一步:" -ForegroundColor Yellow
Write-Host "  1. 运行 enable-testsigning.ps1 启用测试签名（如果尚未启用）"
Write-Host "  2. 运行 install-driver.ps1 安装驱动"
