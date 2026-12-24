# One command to get this lesson ready on Windows (PowerShell):
#   powershell -ExecutionPolicy Bypass -File setup.ps1
Set-Location $PSScriptRoot

Write-Host "1/3 Checking Python 3.11 or newer"
$py = $null
foreach ($cmd in @("py", "python", "python3")) {
    if (Get-Command $cmd -ErrorAction SilentlyContinue) {
        try {
            & $cmd -c "import sys; sys.exit(sys.version_info < (3, 11))" `
                2>$null
            if ($LASTEXITCODE -eq 0) { $py = $cmd; break }
        } catch { }
    }
}
if (-not $py) {
    Write-Host "    Please install Python 3.11+:"
    Write-Host "    https://www.python.org/downloads/"
    exit 1
}

Write-Host "2/3 Making .venv and installing Qdrant's client"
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
function Get-Setting($name, $default) {
    $found = Select-String -Path .env -Pattern "^$name=(\S+)" |
        Select-Object -First 1
    if ($found) { return $found.Matches[0].Groups[1].Value }
    return $default
}

Write-Host "3/3 Laptop models (free, offline, about 2 GB the first time)"
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    foreach ($model in @((Get-Setting "LOCAL_MODEL" "llama3.2"),
                         (Get-Setting "EMBED_MODEL" "all-minilm"))) {
        Write-Host "    $model"
        ollama pull $model
        if ($LASTEXITCODE -ne 0) {
            Write-Host "    Open the Ollama app, then run setup again."
        }
    }
} else {
    Write-Host "    Ollama isn't installed: the lesson replays a saved run."
    Write-Host "    Get it free from https://ollama.com/download"
    Write-Host "    then run setup again."
}

Write-Host ""
Write-Host "Ready. Run:"
Write-Host "  .venv\Scripts\python.exe main.py"
exit 0
