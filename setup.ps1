# One-time setup for KalikeMate on Windows (run from the repo folder):
#   powershell -ExecutionPolicy Bypass -File setup.ps1            # app only
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -WithModel # + fine-tuned CodeT5 (~2 GB download)
param([switch]$WithModel)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backend = Join-Path $root "web_application\itrl_project"
$frontend = Join-Path $root "web_application\itrl_frontend"

Write-Host "== Checking for 64-bit Python 3.12 ..."
& py -3.12 -c "import struct,sys; assert struct.calcsize('P')==8, '32-bit Python'; print(sys.version)"
if ($LASTEXITCODE -ne 0) { throw "Install 64-bit Python 3.12 from python.org first." }

Write-Host "== Backend virtual environment ..."
if (-not (Test-Path "$backend\.venv")) { & py -3.12 -m venv "$backend\.venv" }
& "$backend\.venv\Scripts\python.exe" -m pip install --upgrade pip
& "$backend\.venv\Scripts\python.exe" -m pip install -r "$backend\requirements.txt"
if ($WithModel) {
    & "$backend\.venv\Scripts\python.exe" -m pip install -r "$backend\requirements-model.txt" --extra-index-url https://download.pytorch.org/whl/cpu
    Write-Host "Model libraries installed. Convert the weights once - see README 'Fine-tuned model'."
}

Write-Host "== Frontend packages ..."
Push-Location $frontend
npm install --ignore-scripts      # the old postinstall used chmod, which fails on Windows
node tools/copy-pyodide.cjs       # Python-in-browser runtime for offline use
Pop-Location

Write-Host ""
Write-Host "Done. Start the app with two terminals:"
Write-Host "  1) $backend\.venv\Scripts\python.exe $backend\manage.py runserver 8001"
Write-Host "  2) npm --prefix $frontend run dev      (then open http://localhost:5173)"
