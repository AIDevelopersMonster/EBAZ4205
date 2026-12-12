# Offline implementation from the reviewed 12 December 2026 synthesis DCP.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat',
    [string]$WorkRoot = 'C:\E28'
)
$ErrorActionPreference = 'Stop'
$Source = (Resolve-Path -LiteralPath $Source).Path
$OriginalReports = Join-Path $Source 'reports'
$OriginalDcp = Join-Path $OriginalReports 'ebaz28_synth_private.dcp'
$Tcl = Join-Path $PSScriptRoot 'implement_saved_gpio_dcp.tcl'
$Log = Join-Path $OriginalReports 'synth.log'
$Expected = [ordered]@{
    'synth_check_timing.rpt'   = '57bdd4b49fad907a61f801e5c2eddb4ae0683fd91eba24b976b48daa2b9cf2df'
    'synth_clocks.rpt'         = '9993304d624f3f97de964e8b569655315fd862328fb297a1463c8d276d8b0a11'
    'synth_io.rpt'             = '902ed5343aa129ff8b636d0a31338f5bf0526c0860671fbee5dfda592feeffac'
    'synth_timing_summary.rpt' = '89d1559e090d1d84e110232c65d313cbd0d8f3b8badaab8e918d17b94d622da2'
    'synth_utilization.rpt'    = '0fd6700d720cc92de858f5ea178a49ce74e04212884a9f4026ab9a073031514a'
}
foreach ($File in @($OriginalDcp, $Log, $Tcl, $VivadoPath, (Join-Path $PSScriptRoot 'route_guard.tcl'))) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
if ((Get-Content -LiteralPath $Log -Raw) -notmatch '(?m)^EBAZ28_SYNTH_ONLY_COMPLETE(?:\s|$)') { throw 'STOP: original synth.log lacks completion marker' }
foreach ($Name in $Expected.Keys) {
    $Hash = (Get-FileHash -LiteralPath (Join-Path $OriginalReports $Name) -Algorithm SHA256).Hash
    if ($Hash -ne $Expected[$Name]) { throw "STOP: report differs from reviewed bytes: $Name" }
}
$Work = Join-Path $WorkRoot ('RT_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: work directory exists: $Work" }
$Reports = Join-Path $Work 'reports'
$Evidence = Join-Path $Work 'synth_evidence'
New-Item -ItemType Directory -Force $Reports, $Evidence | Out-Null
foreach ($Name in $Expected.Keys) {
    $Dst = Join-Path $Evidence $Name
    Copy-Item -LiteralPath (Join-Path $OriginalReports $Name) -Destination $Dst
    if ((Get-FileHash -LiteralPath $Dst -Algorithm SHA256).Hash -ne $Expected[$Name]) { throw "STOP: report copy hash mismatch: $Name" }
}
Copy-Item -LiteralPath $Log -Destination $Evidence
$Before = (Get-FileHash -LiteralPath $OriginalDcp -Algorithm SHA256).Hash
$Copy = Join-Path $Work 'ebaz28_synth_input.dcp'
Copy-Item -LiteralPath $OriginalDcp -Destination $Copy
if ((Get-FileHash -LiteralPath $Copy -Algorithm SHA256).Hash -ne $Before) { throw 'STOP: DCP copy hash mismatch' }
$Before | Set-Content -LiteralPath (Join-Path $Reports 'input_dcp_sha256.txt') -Encoding ascii
Write-Host "INPUT DCP SHA256: $Before"
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log "$Reports\route.log" -source $Tcl -tclargs $Copy $Reports
    $RC = $LASTEXITCODE
} finally {
    Pop-Location
    if ((Get-FileHash -LiteralPath $OriginalDcp -Algorithm SHA256).Hash -ne $Before) { throw 'STOP: original synthesized checkpoint changed' }
}
Write-Host "REPORTS: $Reports"
Write-Host "VIVADO EXIT CODE: $RC"
if ($RC -ne 0) { throw "STOP: inspect $Reports\route.log" }
if ((Get-Content -LiteralPath (Join-Path $Reports 'route.log') -Raw) -notmatch '(?m)^EBAZ28_ROUTE_ONLY_COMPLETE(?:\s|$)') { throw 'STOP: route-only completion marker absent' }
