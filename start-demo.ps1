# Starts local FastAPI + Next.js. Real AI is opt-in and may consume credits.
param([switch]$UseRealAi)

$ErrorActionPreference = "Stop"
$previousLocation = Get-Location
$keys = @("DEMO_MODE", "NEXT_PUBLIC_DEMO", "NEXT_PUBLIC_MOCK", "BACKEND_URL", "ALLOW_NO_PROXY_SECRET", "SURVEY_DB", "AI_SERVICE_TOKEN", "AI_SERVICE_URL")
$previous = @{}
foreach ($key in $keys) { $previous[$key] = [Environment]::GetEnvironmentVariable($key, "Process") }
$backend = $null
try {
    if ($UseRealAi) {
        $local = @((Join-Path $PSScriptRoot "backend/.env.local"), (Join-Path $PSScriptRoot ".env.local")) |
            Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if ($local) {
            Get-Content -LiteralPath $local |
                Where-Object { $_ -match '^\s*(AI_SERVICE_(TOKEN|URL))\s*=\s*(\S+)' } |
                ForEach-Object { Set-Item "env:$($Matches[1])" $Matches[3] }
        }
        if (-not $env:AI_SERVICE_TOKEN) { throw "Real AI requires AI_SERVICE_TOKEN from R2." }
        $env:DEMO_MODE = "0"
        $env:NEXT_PUBLIC_DEMO = "0"
        Write-Host "Real AI: fictional recordings will be sent to the team's services and consume credits."
    } else {
        $env:DEMO_MODE = "1"
        $env:NEXT_PUBLIC_DEMO = "1"
        Write-Host "Backend demo: recordings go to local FastAPI; answers are simulated."
    }
    $env:NEXT_PUBLIC_MOCK = "0"
    $env:BACKEND_URL = "http://127.0.0.1:8000"
    $env:ALLOW_NO_PROXY_SECRET = "1"
    $env:SURVEY_DB = "data/sessions.db"

    foreach ($port in @(8000, 3000)) {
        if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
            throw "Port $port is already in use. Stop your existing development server first."
        }
    }
    $backend = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory "$PSScriptRoot/backend" `
        uv -ArgumentList "run", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        if ($backend.HasExited) { throw "Backend exited before startup. Run uv sync --locked and check the backend manually." }
        try {
            $health = Invoke-RestMethod "http://127.0.0.1:8000/health" -TimeoutSec 1
            if ($health.status -eq "ok") { $ready = $true; break }
        } catch { Start-Sleep -Milliseconds 500 }
    }
    if (-not $ready) { throw "Backend did not become ready. Check its dependencies and configuration." }
    Set-Location "$PSScriptRoot/frontend"
    npm.cmd run dev
} finally {
    if ($backend -and -not $backend.HasExited) { taskkill /PID $backend.Id /T /F | Out-Null }
    foreach ($key in $keys) { [Environment]::SetEnvironmentVariable($key, $previous[$key], "Process") }
    Set-Location $previousLocation
}
