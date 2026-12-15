param([switch]$VerifyOnly)
$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
$env:UV_HTTP_TIMEOUT='1200'
$root=$PSScriptRoot
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw 'Install uv and Git first. See START-HERE.ko.md.' }
$python=Join-Path $root 'envs/tools/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
 & uv venv --python 3.11 (Join-Path $root 'envs/tools')
 if ($LASTEXITCODE -ne 0) { throw 'Cannot create tooling environment' }
}
if ($VerifyOnly) {
 & $python (Join-Path $root 'scripts/verify_models.py')
} else {
 & uv pip install --python $python requests remotezip pyyaml
 if ($LASTEXITCODE -ne 0) { throw 'Cannot install download helpers' }
 & $python (Join-Path $root 'scripts/install_models.py')
}
if ($LASTEXITCODE -ne 0) { throw "Setup/check failed: $LASTEXITCODE" }
