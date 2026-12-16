# 动效引擎环境安装（Windows），幂等，可重复执行
# 用法: powershell -ExecutionPolicy Bypass -File install_env.ps1
#        powershell -ExecutionPolicy Bypass -File install_env.ps1 -CheckOnly
param([switch]$CheckOnly = $false)

$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Split-Path -Parent $Here

function Say($m) { Write-Host "[env] $m" -ForegroundColor Cyan }
function Warn($m) { Write-Host "[warn] $m" -ForegroundColor Yellow }

# ---- 1) 找一个真正能跑的 Python 3.10+ ----
$PyExe = $null; $PyArgs = @()
foreach ($cand in @("python", "py -3.13", "py -3.12", "py -3.11", "py -3.10", "py -3")) {
    $parts = $cand.Split(" ")
    $exe = $parts[0]
    $rest = @()
    if ($parts.Count -gt 1) { $rest = $parts[1..($parts.Count - 1)] }
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
    try {
        $probe = & $exe @rest -c "import sys;print(sys.version_info[0]*100+sys.version_info[1])" 2>$null
        if ($LASTEXITCODE -eq 0 -and [int]$probe -ge 310) { $PyExe = $exe; $PyArgs = $rest; break }
    } catch { }
}
if (-not $PyExe) {
    if ($CheckOnly) { throw "未找到 Python 3.10+" }
    Say "未检测到可用 Python，尝试 winget 安装 3.12"
    winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
    $PyExe = "python"; $PyArgs = @()
}
$ver = & $PyExe @PyArgs -c "import sys;print('.'.join(map(str,sys.version_info[:3])))"
Say "Python $ver"

# ---- 2) ffmpeg ----
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    if ($CheckOnly) { Warn "缺少 ffmpeg" }
    else {
        Say "未检测到 ffmpeg，尝试安装"
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
            $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
        } elseif (Get-Command choco -ErrorAction SilentlyContinue) {
            choco install ffmpeg -y
        } else {
            Warn "请手动下载 https://www.gyan.dev/ffmpeg/builds/ 并加入 PATH"
        }
    }
}

# ---- 3) 中文字体 ----
$fonts = @("C:\Windows\Fonts\msyhbd.ttc", "C:\Windows\Fonts\msyh.ttc", "C:\Windows\Fonts\simhei.ttf")
if (-not ($fonts | Where-Object { Test-Path $_ })) {
    Warn "未找到微软雅黑/黑体，请设置 MOTIONFX_FONT 指向中文 ttf/ttc"
}

# ---- 4) Python 依赖 ----
if (-not $CheckOnly) {
    Say "安装依赖（按锁定范围）"
    & $PyExe @PyArgs -m pip install --upgrade pip | Out-Null
    & $PyExe @PyArgs -m pip install --disable-pip-version-check -r (Join-Path $Here "requirements-lock.txt")
    Say "记录本机实际版本到 install\env-actual.txt"
    & $PyExe @PyArgs -m pip freeze | Where-Object { $_ -match "^(numpy|opencv-python-headless|pillow|scipy|edge-tts)==" } |
        Set-Content -Path (Join-Path $Here "env-actual.txt") -Encoding UTF8
}

# ---- 5) 自检 + 冒烟 ----
Push-Location $Root
try {
    Say "环境自检"
    & $PyExe @PyArgs make.py doctor
    if ($LASTEXITCODE -ne 0) { throw "自检未通过：缺依赖或字体" }
    if (-not $CheckOnly) {
        Say "冒烟渲染 2.8 秒"
        $env:WORKERS = "2"
        & $PyExe @PyArgs make.py render specs\smoke.json smoke.mp4
        if ($LASTEXITCODE -ne 0) { throw "冒烟渲染失败" }
        Say "通过：$Root\smoke.mp4"
    }
} finally { Pop-Location }

Say "完成。日常：python make.py render specs\demo.json out.mp4"
