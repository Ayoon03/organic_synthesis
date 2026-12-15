param(
 [Parameter(Mandatory=$true)]
 [ValidateSet('aizynthfinder','synthex','synthex-demo','context','parrot','rxn-yields','drfp')]
 [string]$Model,
 [string]$Smiles,
 [string]$Output
)
$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$root=$PSScriptRoot
$cfg=Get-Content -Raw -Encoding UTF8 (Join-Path $root 'local-config.json') | ConvertFrom-Json
if (-not $Output) {
 $extension=if ($Model -like 'synthex*') { '' } else { '.json' }
 $Output=Join-Path $root ('results/'+$Model+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+$extension)
}
$Output=[System.IO.Path]::GetFullPath($Output)
if ($Model -notin @('synthex-demo','rxn-yields') -and -not $Smiles) { throw 'Supply -Smiles (target for route models, reaction SMILES for condition/yield models).' }
switch ($Model) {
 'aizynthfinder' {
  & (Join-Path $cfg.aizynthfinder '.venv/Scripts/python.exe') (Join-Path $root 'scripts/aizynth_predict.py') --smiles $Smiles --config (Join-Path $cfg.aizynthfinder 'public-data/config.yml') --output $Output
 }
 'synthex-demo' {
  Push-Location $cfg.synthex
  try { & '.venv/Scripts/python.exe' demo/run_demo.py --output $Output } finally { Pop-Location }
 }
 'synthex' {
  Push-Location $cfg.synthex
  try { & uv run --no-sync --env-file .env synthex plan $Smiles --config configs/synthex.local.yml --output $Output } finally { Pop-Location }
 }
 'context' {
  $requestPath=Join-Path $root ('results/context-request-'+[guid]::NewGuid().ToString('N')+'.json')
  @{reaction_smiles=$Smiles;top_k=3} | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath $requestPath
  $rootForward=$root.Replace('\','/')
  $wslRoot=(& wsl -d $cfg.wsl_distribution -- wslpath -a -u $rootForward)
  if ($LASTEXITCODE -ne 0) { throw 'WSL path translation failed' }
  $wslRoot=$wslRoot.Trim()
  $relativeRequest='results/'+[IO.Path]::GetFileName($requestPath)
  $contextResult='results/context-result-'+[guid]::NewGuid().ToString('N')+'.json'
  & wsl -d $cfg.wsl_distribution -- docker run --rm --network none -e OMP_NUM_THREADS=2 -e TF_NUM_INTRAOP_THREADS=2 -e TF_NUM_INTEROP_THREADS=2 -v "${wslRoot}:/workspace" -w /workspace/repos/context_recommender $cfg.context_image python /workspace/scripts/context_predict.py "/workspace/$relativeRequest" "/workspace/$contextResult"
  if ($LASTEXITCODE -ne 0) { throw 'ASKCOS inference failed' }
  New-Item -ItemType Directory -Force ([IO.Path]::GetDirectoryName($Output)) | Out-Null
  Copy-Item -LiteralPath (Join-Path $root $contextResult) -Destination $Output
 }
 'parrot' {
  & (Join-Path $root 'envs/parrot/Scripts/python.exe') (Join-Path $root 'scripts/parrot_predict.py') --reaction $Smiles --output $Output
 }
 'rxn-yields' {
  $rxnArgs=@('--output',$Output)
  if ($Smiles) { $rxnArgs+=@('--reaction',$Smiles) }
  & (Join-Path $root 'envs/rxn-yields/Scripts/python.exe') (Join-Path $root 'scripts/rxn_yields_predict.py') @rxnArgs
 }
 'drfp' {
  & (Join-Path $root 'envs/drfp/Scripts/python.exe') (Join-Path $root 'scripts/drfp_predict.py') --reaction $Smiles --output $Output
 }
}
if ($LASTEXITCODE -ne 0) { throw "$Model exited with code $LASTEXITCODE" }
Write-Output "Result: $Output"
