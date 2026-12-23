# One command to get this lesson ready on Windows (PowerShell):
#   powershell -ExecutionPolicy Bypass -File setup.ps1
Set-Location $PSScriptRoot

Write-Host "1/4 Checking Python 3.10 or newer"
$py = $null
foreach ($cmd in @("py", "python", "python3")) {
    if (Get-Command $cmd -ErrorAction SilentlyContinue) {
        try {
            & $cmd -c "import sys; sys.exit(sys.version_info < (3, 10))" `
                2>$null
            if ($LASTEXITCODE -eq 0) { $py = $cmd; break }
        } catch { }
    }
}
if (-not $py) {
    Write-Host "    Please install Python 3.10+:"
    Write-Host "    https://www.python.org/downloads/"
    exit 1
}

Write-Host "2/4 Making .venv (the program itself needs no packages)"
if (Get-Command uv -ErrorAction SilentlyContinue) {
    Write-Host "    using uv"
    uv venv -q --allow-existing .venv
    uv pip install -q --python .venv\Scripts\python.exe -r requirements.txt
} else {
    Write-Host "    using $py -m venv"
    & $py -m venv .venv
    .venv\Scripts\python.exe -m pip install -q -r requirements.txt
}
if ($LASTEXITCODE -ne 0) { Write-Host "    Installing failed."; exit 1 }

if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$model = "llama3.2:1b"
$found = Select-String -Path .env -Pattern '^LOCAL_MODEL=(\S+)' |
    Select-Object -First 1
if ($found) { $model = $found.Matches[0].Groups[1].Value }

Write-Host "3/4 Laptop model $model (free, offline)"
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    ollama pull $model
    if ($LASTEXITCODE -ne 0) {
        Write-Host "    Open the Ollama app, then run setup again."
    }
} else {
    Write-Host "    Ollama isn't installed: the laptop half shows a sample."
    Write-Host "    Get it free from https://ollama.com/download"
    Write-Host "    then run setup again."
}

Write-Host "4/4 Cloud model (optional)"
$hasModel = Select-String -Path .env -Pattern '^MODEL=\S' -Quiet
$hasUrl = Select-String -Path .env -Pattern '^BASE_URL=\S' -Quiet
if ($hasModel -and $hasUrl) {
    Write-Host "    Cloud provider set in .env"
} else {
    Write-Host "    No cloud provider in .env yet: that half shows a sample."
    Write-Host "    To try one: fill in BASE_URL, API_KEY and MODEL in .env"
}

Write-Host ""
Write-Host "Ready. Run:"
Write-Host "  .venv\Scripts\python.exe main.py"
