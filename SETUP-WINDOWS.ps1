$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$PythonSelector = $null
$Launcher = Get-Command py -ErrorAction SilentlyContinue

if ($Launcher) {
    foreach ($Candidate in @('-3.12', '-3.13', '-3.11')) {
        & py $Candidate -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 14) else 1)" *> $null
        if ($LASTEXITCODE -eq 0) {
            $PythonSelector = $Candidate
            break
        }
    }
}

if (-not $PythonSelector) {
    $PythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $PythonCommand) {
        throw 'Python 3.11, 3.12, or 3.13 is required. Install Python from https://www.python.org/downloads/windows/ and try again.'
    }
    & python -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 14) else 1)" *> $null
    if ($LASTEXITCODE -ne 0) {
        throw 'Python 3.11, 3.12, or 3.13 is required. Check your installed Python version.'
    }
}

function Invoke-SelectedPython {
    param([string[]]$Arguments)

    if ($PythonSelector) {
        & py $PythonSelector @Arguments
    } else {
        & python @Arguments
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Python command failed: $($Arguments -join ' ')"
    }
}

Invoke-SelectedPython @('-m', 'venv', '.venv')
$VenvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not upgrade pip.' }

& $VenvPython -m pip install -e '.[dev]'
if ($LASTEXITCODE -ne 0) { throw 'Could not install SIKA and its development dependencies.' }

Write-Host ''
Write-Host 'SIKA setup completed.' -ForegroundColor Green
Write-Host 'Start SIKA with: .\.venv\Scripts\python.exe -m sika.app' -ForegroundColor Cyan
Write-Host 'Run tests with:   .\.venv\Scripts\python.exe -m pytest -q' -ForegroundColor Cyan
