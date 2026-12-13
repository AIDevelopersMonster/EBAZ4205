# EBAZ-28.2R: offline clock solver trial, on a fresh COPY of the successful GPIO BD.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat',
    [string]$WorkRoot = 'C:\E28'
)
$ErrorActionPreference = 'Stop'
$Source = (Resolve-Path -LiteralPath $Source).Path
$Project = Join-Path $Source 'ps7_reference'
$Tcl = Join-Path $PSScriptRoot 'trial_factory_runtime_clocks.tcl'
$XprRel = 'ps7_reference\ps7_reference.xpr'
$BdRel = 'ps7_reference\ps7_reference.srcs\sources_1\bd\ps7_reference_bd\ps7_reference_bd.bd'
$OrigLog = Join-Path $Source 'reports\vivado.log'
foreach ($File in @((Join-Path $Source $XprRel), (Join-Path $Source $BdRel), $OrigLog, $Tcl, $VivadoPath)) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
$Text = Get-Content -LiteralPath $OrigLog -Raw
foreach ($Marker in @('EBAZ28_CLOCK_SHARED_NET_PASS','EBAZ28_GPIO_RESET_CLOCK_METADATA_PASS','EBAZ28_PS7_GPIO_DELTA_GATE_PASS','EBAZ28_BD_WRAPPER_CREATED_OFFLINE_ONLY','EBAZ28_BD_ONLY_COMPLETE')) {
    if ($Text -notmatch ('(?m)^' + [regex]::Escape($Marker) + '(?:\s|$)')) { throw "STOP: source lacks actual marker $Marker" }
}
$Work = Join-Path $WorkRoot ('FC_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: directory exists: $Work" }
$Reports = Join-Path $Work 'reports'
$Evidence = Join-Path $Reports 'source_evidence'
New-Item -ItemType Directory -Force $Evidence | Out-Null
$Before = @{}
foreach ($Rel in @($XprRel,$BdRel)) {
    $Before[$Rel] = (Get-FileHash -LiteralPath (Join-Path $Source $Rel) -Algorithm SHA256).Hash
}
Copy-Item -LiteralPath $Project -Destination $Work -Recurse
foreach ($Name in @('vivado.log','ps7_before.tcllist','ps7_after.tcllist','ps7_gpio_accepted_delta.tcllist')) {
    $File = Join-Path $Source ('reports\' + $Name)
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "STOP: missing evidence $Name" }
    Copy-Item -LiteralPath $File -Destination $Evidence
}
$Hashes = foreach ($Rel in @($XprRel,$BdRel)) {
    $Hash = (Get-FileHash -LiteralPath (Join-Path $Work $Rel) -Algorithm SHA256).Hash
    if ($Hash -ne $Before[$Rel]) { throw "STOP: copy SHA256 mismatch: $Rel" }
    "$Hash  $Rel"
}
$Hashes | Set-Content -LiteralPath (Join-Path $Reports 'copied_input_sha256.txt') -Encoding utf8
$RC = -1
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log "$Reports\factory_clock.log" -source $Tcl -tclargs (Join-Path $Work $XprRel) (Join-Path $Work $BdRel) $Reports
    $RC = $LASTEXITCODE
} finally {
    Pop-Location
    foreach ($Rel in @($XprRel,$BdRel)) {
        if ((Get-FileHash -LiteralPath (Join-Path $Source $Rel) -Algorithm SHA256).Hash -ne $Before[$Rel]) {
            throw "STOP: ORIGINAL changed: $Rel"
        }
    }
    Write-Host "ORIGINAL XPR/BD HASHES UNCHANGED"
    Write-Host "REPORTS: $Reports"
    Write-Host "VIVADO EXIT CODE: $RC"
}
if ($RC -ne 0) { throw "STOP: review factory_clock.log and snapshots; no automatic continuation" }
if ((Get-Content -LiteralPath (Join-Path $Reports 'factory_clock.log') -Raw) -notmatch '(?m)^EBAZ28_FACTORY_CLOCK_TRIAL_REVIEW_READY(?:\s|$)') {
    throw 'STOP: trial completion marker absent'
}
Write-Host 'REVIEW ONLY. No approval to synthesize or program this copy yet.'
