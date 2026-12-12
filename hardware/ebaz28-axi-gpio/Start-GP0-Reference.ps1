# EBAZ-28.2, offline only: use a NEW working copy of the imported PS7.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat',
    [string]$WorkRoot = 'C:\E28'
)
$ErrorActionPreference = 'Stop'
$Source = (Resolve-Path -LiteralPath $Source).Path
$Project = Join-Path $Source 'ps7_reference'
$Requested = Join-Path $Source 'ps7_reference_requested.tcllist'
$Tcl = Join-Path $PSScriptRoot 'enable_gp0_reference_and_gpio.tcl'
foreach ($File in @((Join-Path $Project 'ps7_reference.xpr'), $Requested, $Tcl, $VivadoPath)) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
$Work = Join-Path $WorkRoot ('GP0_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: work directory exists: $Work" }
$Reports = Join-Path $Work 'reports'
New-Item -ItemType Directory -Force $Reports | Out-Null
Copy-Item -LiteralPath $Project -Destination $Work -Recurse
$Xpr = Join-Path $Work 'ps7_reference\ps7_reference.xpr'
$Bd = Join-Path $Work 'ps7_reference\ps7_reference.srcs\sources_1\bd\ps7_reference_bd\ps7_reference_bd.bd'
foreach ($File in @($Xpr, $Bd)) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log "$Reports\vivado.log" -source $Tcl -tclargs $Xpr $Bd $Reports $Requested
    $RC = $LASTEXITCODE
} finally {
    Pop-Location
}
Write-Host "REPORTS: $Reports"
Write-Host "VIVADO EXIT CODE: $RC"
if ($RC -ne 0) { throw "STOP: Vivado failed, inspect $Reports\vivado.log" }
