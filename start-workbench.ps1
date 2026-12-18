$ErrorActionPreference = "Stop"
$siteDir = Join-Path $PSScriptRoot "phase3-personal-site"
$url = "http://127.0.0.1:5173/"

Set-Location $siteDir

if (-not (Test-Path (Join-Path $siteDir "node_modules"))) {
    Write-Host "[首次运行] 正在安装依赖，请稍候..." -ForegroundColor Cyan
    npm install
}

Write-Host ""
Write-Host "正在启动 WORKBENCH 个人工作台 ($url)..." -ForegroundColor Cyan
Write-Host "服务就绪后将自动打开浏览器；不用时直接关闭此窗口或按 Ctrl+C 即可停止。" -ForegroundColor DarkGray
Write-Host ""

# Background waiter: opens browser the exact moment 127.0.0.1:5173 starts accepting connections
$waitJob = Start-Job -ScriptBlock {
    param($targetUrl)
    for ($i = 0; $i -lt 100; $i++) {
        try {
            $tcp = New-Object System.Net.Sockets.TcpClient
            $async = $tcp.BeginConnect("127.0.0.1", 5173, $null, $null)
            if ($async.AsyncWaitHandle.WaitOne(250, $false) -and $tcp.Connected) {
                $tcp.Close()
                Start-Process $targetUrl
                break
            }
            $tcp.Close()
        } catch {
            # keep waiting
        }
        Start-Sleep -Milliseconds 300
    }
} -ArgumentList $url

try {
    & npx vitepress dev docs --host 127.0.0.1 --port 5173
} finally {
    Stop-Job $waitJob -ErrorAction SilentlyContinue | Out-Null
    Remove-Job $waitJob -Force -ErrorAction SilentlyContinue | Out-Null
}
