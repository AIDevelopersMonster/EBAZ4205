# EBAZ-28.2: synthesize a fresh copy of the successful GP0 BD-only project.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat',
    [string]$WorkRoot = 'C:\E28'
)
$ErrorActionPreference = 'Stop'
$Source = (Resolve-Path -LiteralPath $Source).Path
$Project = Join-Path $Source 'ps7_reference'
$OriginalReports = Join-Path $Source 'reports'
$Tcl = Join-Path $PSScriptRoot 'synth_saved_gpio_bd.tcl'
$XprRel = 'ps7_reference\ps7_reference.xpr'
$BdRel = 'ps7_reference\ps7_reference.srcs\sources_1\bd\ps7_reference_bd\ps7_reference_bd.bd'
$Log = Join-Path $OriginalReports 'vivado.log'
foreach ($File in @((Join-Path $Source $XprRel), (Join-Path $Source $BdRel), $Log, $Tcl, $VivadoPath)) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
$Text = Get-Content -LiteralPath $Log -Raw
foreach ($Marker in @('EBAZ28_CLOCK_SHARED_NET_PASS', 'EBAZ28_GPIO_RESET_CLOCK_METADATA_PASS', 'EBAZ28_PS7_GPIO_DELTA_GATE_PASS', 'EBAZ28_BD_WRAPPER_CREATED_OFFLINE_ONLY', 'EBAZ28_BD_ONLY_COMPLETE')) {
    if ($Text -notmatch ('(?m)^' + [regex]::Escape($Marker) + '(?:\s|$)')) { throw "STOP: original log lacks actual result $Marker" }
}
$EvidenceFiles = @('vivado.log','ps7_before.tcllist','ps7_after.tcllist','ps7_gpio_accepted_delta.tcllist')
foreach ($Name in $EvidenceFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $OriginalReports $Name) -PathType Leaf)) { throw "STOP: missing BD evidence $Name" }
}
$Work = Join-Path $WorkRoot ('SY_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: work directory exists: $Work" }
$Reports = Join-Path $Work 'reports'
$Evidence = Join-Path $Reports 'bd_evidence'
New-Item -ItemType Directory -Force $Evidence | Out-Null
Copy-Item -LiteralPath $Project -Destination $Work -Recurse
foreach ($Name in $EvidenceFiles) {
    Copy-Item -LiteralPath (Join-Path $OriginalReports $Name) -Destination $Evidence
}
$Hashes = foreach ($Rel in @($XprRel, $BdRel)) {
    $Before = (Get-FileHash -LiteralPath (Join-Path $Source $Rel) -Algorithm SHA256).Hash
    $After = (Get-FileHash -LiteralPath (Join-Path $Work $Rel) -Algorithm SHA256).Hash
    if ($Before -ne $After) { throw "STOP: copy SHA256 mismatch: $Rel" }
    "$After  $Rel"
}
$Hashes | Set-Content -LiteralPath (Join-Path $Reports 'copied_input_sha256.txt') -Encoding utf8
$Xpr = Join-Path $Work $XprRel
$Bd = Join-Path $Work $BdRel
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log "$Reports\synth.log" -source $Tcl -tclargs $Xpr $Bd $Reports
    $RC = $LASTEXITCODE
} finally {
    Pop-Location
}
Write-Host "REPORTS: $Reports"
Write-Host "VIVADO EXIT CODE: $RC"
if ($RC -ne 0) { throw "STOP: inspect $Reports\synth.log" }
if ((Get-Content -LiteralPath (Join-Path $Reports 'synth.log') -Raw) -notmatch '(?m)^EBAZ28_SYNTH_ONLY_COMPLETE(?:\s|$)') { throw 'STOP: synthesis completion marker absent' }
