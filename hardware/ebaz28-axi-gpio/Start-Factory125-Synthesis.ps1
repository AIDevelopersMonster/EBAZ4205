# EBAZ-28.2R FACTORY_125: offline synthesis of the audited FC project COPY.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat'
)
$ErrorActionPreference = 'Stop'
$Root = 'C:\E28'
$Source = (Resolve-Path -LiteralPath $Source).Path
if ($Source -ne (Join-Path $Root 'FC_20261214_045703_208')) {
    throw 'STOP: require the explicitly reviewed FC_20261214_045703_208'
}
$Project = Join-Path $Source 'ps7_reference'
$OriginalReports = Join-Path $Source 'reports'
$Tcl = Join-Path $PSScriptRoot 'synth_factory125_gpio_bd.tcl'
$XprRel = 'ps7_reference\ps7_reference.xpr'
$BdRel = 'ps7_reference\ps7_reference.srcs\sources_1\bd\ps7_reference_bd\ps7_reference_bd.bd'
$Log = Join-Path $OriginalReports 'factory_clock.log'
$Snapshot = Join-Path $OriginalReports 'factory_clock_after_validate.tcllist'
foreach ($File in @((Join-Path $Source $XprRel),(Join-Path $Source $BdRel),$Log,$Snapshot,$Tcl,$VivadoPath)) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
$ReviewedSha = 'EF2C883B6C1424EDF41DE5CF32FCA93D8CD280E330E2D08A5E773F3D66583F73'
if ((Get-FileHash -LiteralPath $Snapshot -Algorithm SHA256).Hash -ne $ReviewedSha) {
    throw 'STOP: reviewed PS7 snapshot hash mismatch'
}
$Text = Get-Content -LiteralPath $Log -Raw
foreach ($Marker in @('EBAZ28_FACTORY_CLOCK_TRIAL_REVIEW_READY','EBAZ28_GPIO_RESET_CLOCK_METADATA_PASS FCLK0_HZ=125000000','FACTORY_CLOCK_TARGET_MATCH FCLK0 125000000 {IO PLL} 4 2','FACTORY_CLOCK_TARGET_MATCH FCLK3 41666668 {IO PLL} 6 4')) {
    if ($Text -notmatch ('(?m)^' + [regex]::Escape($Marker) + '(?:\s|$)')) { throw "STOP: missing actual result $Marker" }
}
$Work = Join-Path $Root ('SY125_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: work directory exists: $Work" }
$Reports = Join-Path $Work 'reports'
$Evidence = Join-Path $Reports 'fc_evidence'
New-Item -ItemType Directory -Force $Evidence | Out-Null
$Hashes = @{}
foreach ($Rel in @($XprRel,$BdRel)) {
    $Hashes[$Rel] = (Get-FileHash -LiteralPath (Join-Path $Source $Rel) -Algorithm SHA256).Hash
}
Copy-Item -LiteralPath $Project -Destination $Work -Recurse
# Reject reparse points to avoid writing through links to another project.
if (@(Get-ChildItem -LiteralPath (Join-Path $Work 'ps7_reference') -Recurse -Force -Attributes ReparsePoint).Count -ne 0) {
    throw 'STOP: copied project contains reparse points'
}
$HashLines = foreach ($Rel in @($XprRel,$BdRel)) {
    $Actual = (Get-FileHash -LiteralPath (Join-Path $Work $Rel) -Algorithm SHA256).Hash
    if ($Actual -ne $Hashes[$Rel]) { throw "STOP: copy SHA256 mismatch: $Rel" }
    "$Actual  $Rel"
}
$HashLines | Set-Content -LiteralPath (Join-Path $Reports 'copied_input_sha256.txt') -Encoding utf8
foreach ($Name in @('factory_clock.log','factory_clock_before.tcllist','factory_clock_after_validate.tcllist','factory_clock_delta.tcllist','factory_clocks_after_validate.tcllist')) {
    Copy-Item -LiteralPath (Join-Path $OriginalReports $Name) -Destination $Evidence
}
if ((Get-FileHash -LiteralPath (Join-Path $Evidence 'factory_clock_after_validate.tcllist') -Algorithm SHA256).Hash -ne $ReviewedSha) {
    throw 'STOP: reviewed snapshot copy changed'
}
@(
    'branch=FACTORY_125'
    "source=$Source"
    "work=$Work"
    'FCLK0_HZ=125000000'
    'FCLK3_HZ=41666668'
    'IO_PLL_FDIV=30'
    "reviewed_ps7_snapshot_sha256=$ReviewedSha"
    'scope=SYNTHESIS_ONLY'
    'hardware_approval=NO'
) | Set-Content -LiteralPath (Join-Path $Reports 'build_manifest.txt') -Encoding utf8
$RC = -1
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log "$Reports\synth.log" -source $Tcl -tclargs (Join-Path $Work $XprRel) (Join-Path $Work $BdRel) $Reports
    $RC = $LASTEXITCODE
} finally {
    Pop-Location
    foreach ($Rel in @($XprRel,$BdRel)) {
        if ((Get-FileHash -LiteralPath (Join-Path $Source $Rel) -Algorithm SHA256).Hash -ne $Hashes[$Rel]) {
            throw "STOP: ORIGINAL changed: $Rel"
        }
    }
    Write-Host 'ORIGINAL XPR/BD HASHES UNCHANGED'
    Write-Host "REPORTS: $Reports"
    Write-Host "VIVADO EXIT CODE: $RC"
    $Archive = Join-Path $Root ((Split-Path $Work -Leaf) + '_Reports.zip')
    if (Test-Path -LiteralPath $Archive) { throw "STOP: archive already exists: $Archive" }
    # Keep DCP in the work directory, not the small diagnostic archive.
    $ReportItems = @(Get-ChildItem -LiteralPath $Reports -Force | Where-Object Extension -ne '.dcp' | ForEach-Object FullName)
    Compress-Archive -LiteralPath $ReportItems -DestinationPath $Archive
    Write-Host "REPORT ARCHIVE: $Archive"
    Write-Host "ARCHIVE SHA256: $((Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash)"
}
if ($RC -ne 0) { throw 'STOP: inspect archived synthesis reports' }
if ((Get-Content -LiteralPath (Join-Path $Reports 'synth.log') -Raw) -notmatch '(?m)^EBAZ28_FACTORY125_SYNTH_ONLY_COMPLETE(?:\s|$)') {
    throw 'STOP: factory125 synthesis completion marker absent'
}
Write-Host 'SYNTHESIS ONLY. ROUTE AND HARDWARE APPROVAL: NO.'
