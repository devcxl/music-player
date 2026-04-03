# sync-upstream.ps1 - 同步微软 SysVAD 上游样例到当前仓库
# 仅在 Windows PowerShell 环境中执行

param(
    [string]$RepoUrl = "https://github.com/microsoft/Windows-driver-samples.git",
    [string]$SparsePath = "audio/sysvad",
    [string]$WilRepoUrl = "https://github.com/microsoft/wil.git"
)

$ErrorActionPreference = "Stop"

function Write-Step($message) {
    Write-Host "[同步上游] $message" -ForegroundColor Cyan
}

function Write-Fail($message) {
    Write-Host "[错误] $message" -ForegroundColor Red
    exit 1
}

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$targetRoot = Resolve-Path (Join-Path $scriptRoot "..")
$wilTargetRoot = Join-Path (Resolve-Path (Join-Path $scriptRoot "..\..\..")) "wil"
$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("sysvad-sync-" + [System.Guid]::NewGuid().ToString("N"))

Write-Step "目标目录: $targetRoot"

if (-not $IsWindows) {
    Write-Fail "此脚本只能在 Windows 上运行"
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Fail "未找到 git。请先安装 Git for Windows"
}

Write-Step "创建临时目录..."
New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null

try {
    Write-Step "稀疏克隆上游仓库..."
    git clone --depth 1 --filter=blob:none --sparse $RepoUrl $tempRoot
    if ($LASTEXITCODE -ne 0) {
        Write-Fail "git clone 失败。请检查网络或仓库地址"
    }

    Push-Location $tempRoot
    git sparse-checkout set $SparsePath
    if ($LASTEXITCODE -ne 0) {
        Write-Fail "git sparse-checkout 失败。请检查路径是否正确: $SparsePath"
    }
    Pop-Location

    $upstreamRoot = Join-Path $tempRoot $SparsePath
    if (-not (Test-Path $upstreamRoot)) {
        Write-Fail "未找到上游路径: $upstreamRoot"
    }

    Write-Step "复制上游样例到目标目录..."
    $robocopyLog = Join-Path $tempRoot "robocopy.log"
    $robocopyArgs = @(
        $upstreamRoot,
        $targetRoot,
        "/E",
        "/R:2",
        "/W:1",
        "/XD", "scripts", "build-output",
        "/XF", "README.md",
        "/NFL",
        "/NDL",
        "/NJH",
        "/NJS",
        "/LOG:$robocopyLog"
    )

    & robocopy @robocopyArgs | Out-Null
    $robocopyCode = $LASTEXITCODE
    if ($robocopyCode -ge 8) {
        Write-Fail "robocopy 复制失败，返回码: $robocopyCode。请查看日志: $robocopyLog"
    }

    Write-Step "同步 WIL 头文件..."
    $wilTempRoot = Join-Path $tempRoot "wil-repo"
    git clone --depth 1 $WilRepoUrl $wilTempRoot
    if ($LASTEXITCODE -ne 0) {
        Write-Fail "WIL 仓库同步失败。请检查网络或仓库地址"
    }

    New-Item -ItemType Directory -Path $wilTargetRoot -Force | Out-Null
    $wilIncludeSource = Join-Path $wilTempRoot "include"
    if (-not (Test-Path $wilIncludeSource)) {
        Write-Fail "未找到 WIL include 目录: $wilIncludeSource"
    }

    $wilRobocopyLog = Join-Path $tempRoot "wil-robocopy.log"
    & robocopy $wilIncludeSource (Join-Path $wilTargetRoot "include") /E /R:2 /W:1 /NFL /NDL /NJH /NJS "/LOG:$wilRobocopyLog" | Out-Null
    $wilRobocopyCode = $LASTEXITCODE
    if ($wilRobocopyCode -ge 8) {
        Write-Fail "WIL 头文件复制失败，返回码: $wilRobocopyCode。请查看日志: $wilRobocopyLog"
    }

    Write-Step "同步完成。建议下一步执行:"
    Write-Host "  1. 检查 native/windows/sysvad-driver 下的上游文件是否完整" -ForegroundColor Yellow
    Write-Host "  2. 检查 native/wil/include 是否存在" -ForegroundColor Yellow
    Write-Host "  3. 运行 build-driver.ps1 验证样例能否构建" -ForegroundColor Yellow
} finally {
    if (Test-Path $tempRoot) {
        Remove-Item -Path $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
