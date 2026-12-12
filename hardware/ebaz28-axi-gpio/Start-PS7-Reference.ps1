# Create an offline PS7 reference candidate from a pinned, MIT-licensed public source.
# No external Tcl is executed. No hardware connection, synthesis or programming.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$VivadoPath,
    [string]$WorkRoot = (Join-Path $HOME 'EBAZ4205_PS7_CANDIDATES')
)
$ErrorActionPreference = 'Stop'
$VivadoPath = (Resolve-Path -LiteralPath $VivadoPath).Path
if (-not (Test-Path -LiteralPath $VivadoPath -PathType Leaf)) { throw 'Vivado not found' }
$git = (Get-Command git.exe -ErrorAction Stop).Source
$tcl = Join-Path $PSScriptRoot 'prepare_ps7_reference.tcl'
if (-not (Test-Path -LiteralPath $tcl -PathType Leaf)) { throw 'Missing project Tcl' }
$ref = 'e72fd06a69686596ef210c8cc1d8a0ea071180e1'
$base = "https://raw.githubusercontent.com/KeitetsuWorks/EBAZ4205/$ref"
$run = Join-Path $WorkRoot ('reference-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Force -Path $run | Out-Null
$run = (Resolve-Path -LiteralPath $run).Path
$inputFile = Join-Path $run 'upstream-reference.tcl'
$licenseFile = Join-Path $run 'UPSTREAM-LICENSE.txt'
function Get-VerifiedReference([string]$Url,[string]$Path,[string]$Expected) {
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Path
    $actual = (& $git hash-object --no-filters -- $Path | Select-Object -Last 1).Trim()
    if ($LASTEXITCODE -ne 0 -or $actual -ne $Expected) { throw "Reference blob mismatch: $Path" }
    Write-Host "REFERENCE_BLOB_OK=$actual"
}
Get-VerifiedReference "$base/vivado/ebaz4205.tcl" $inputFile '8c4ba8116e9f9e58e8aeff3760a5a23ab36bf774'
Get-VerifiedReference "$base/LICENSE" $licenseFile '7cf3def7123e188bab2a1b14b60c20566f343620'
Write-Host "CANDIDATE_DIR=$run"
Push-Location $run
try {
    & $VivadoPath -mode batch -nojournal -log (Join-Path $run 'reference-vivado.log') -source $tcl -tclargs $inputFile $run
    if ($LASTEXITCODE -ne 0) { throw "Vivado import failed; inspect $run" }
} finally { Pop-Location }
Write-Host "CANDIDATE_DIR=$run"
Write-Host 'REFERENCE CANDIDATE ONLY. DO NOT PROGRAM THE BOARD.'
