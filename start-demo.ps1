# Runs the R1 backend and the patient app together.
# With AI_SERVICE_TOKEN in backend/.env.local (ignored by Git) it uses R2's real
# AI service; without it, demo mode (no AI). Fictional data only.
$local = "$PSScriptRoot/backend/.env.local"
if (Test-Path $local) {
    Get-Content $local | Where-Object { $_ -match '^\s*(AI_SERVICE_(TOKEN|URL))\s*=\s*(\S+)' } |
        ForEach-Object { Set-Item "env:$($Matches[1])" $Matches[3] }
}
if ($env:AI_SERVICE_TOKEN) {
    $env:DEMO_MODE = "0"
    $env:NEXT_PUBLIC_DEMO = "0"
    Write-Host "Using R2's real AI service. Recordings are sent to it: fictional speech only."
}
else {
    $env:DEMO_MODE = "1"
    $env:NEXT_PUBLIC_DEMO = "1"
    Write-Host "Demo mode: no AI, answers are simulated."
}
$env:ALLOW_NO_PROXY_SECRET = "1"
$env:SURVEY_DB = "data/sessions.db"

$backend = Start-Process -PassThru -NoNewWindow -WorkingDirectory "$PSScriptRoot/backend" `
    uv -ArgumentList "run", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"
try {
    Set-Location "$PSScriptRoot/frontend"
    npm run dev
}
finally {
    taskkill /PID $backend.Id /T /F | Out-Null
    Set-Location $PSScriptRoot
}
