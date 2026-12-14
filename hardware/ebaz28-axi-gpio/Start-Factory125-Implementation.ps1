# EBAZ-28.2R FACTORY_125: offline implementation from the reviewed SY125 DCP.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat'
)
$ErrorActionPreference = 'Stop'
$Root = 'C:\E28'
$Source = (Resolve-Path -LiteralPath $Source).Path
if ($Source -ne (Join-Path $Root 'SY125_20261214_140645_736')) {
    throw 'STOP: require reviewed FACTORY_125 synthesis source SY125_20261214_140645_736'
}
$OriginalReports = Join-Path $Source 'reports'
$OriginalDcp = Join-Path $OriginalReports 'ebaz28_synth_private.dcp'
$Tcl = Join-Path $PSScriptRoot 'implement_factory125_gpio_dcp.tcl'
$Expected = [ordered]@{
    'build_manifest.txt'          = 'f7e926258117af9e02dee9276c55d253d43a48f2826d2b72878ba5a3de698936'
    'copied_input_sha256.txt'      = '58e5f35e85ab0651e8c86ea639077e8ef7178850025b0fe523fde21fce489033'
    'ps7_reopened.tcllist'         = 'ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73'
    'ps7_revalidated.tcllist'      = 'ef2c883b6c1424edf41de5cf32fca93d8cd280e330e2d08a5e773f3d66583f73'
    'synth_check_timing.rpt'       = '20bfc0c8731394d1373096552b3692063499076078a09e6605c4b7241225c1c8'
    'synth_clocks.rpt'             = 'ea44d143bca134aff005d873cf695b70490be0ede1dd32aa81ffd41d750155f5'
    'synth_io.rpt'                 = 'd54d8663615e8799d6fab03f77a83442f407807d6c15378a4ea972745ab30ad1'
    'synth_timing_summary.rpt'     = '08cb337b984b8bced9935ae8b3cdc902c50d6d681b0011afbbbc2d6aa4754791'
    'synth_utilization.rpt'        = 'd6513881c2948964a48d69d6fe348d862b4dadcf9b18d0b1107977712f4bcf1e'
    'synth.log'                    = '07dc998dba57597ad7201a781738f427db72d060852e3e50276cdbc569b77430'
}
foreach ($File in @($OriginalDcp,$Tcl,$VivadoPath,(Join-Path $PSScriptRoot 'route_guard.tcl'))) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
foreach ($Name in $Expected.Keys) {
    $File = Join-Path $OriginalReports $Name
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
    if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $Expected[$Name]) { throw "STOP: report differs from independently reviewed bytes: $Name" }
}
$Text = Get-Content -LiteralPath (Join-Path $OriginalReports 'synth.log') -Raw
foreach ($Marker in @('FACTORY125_PS7_SNAPSHOT_MATCH ps7_reopened.tcllist 878','FACTORY125_PS7_SNAPSHOT_MATCH ps7_revalidated.tcllist 878','FACTORY125_IP_REGENERATION_PASS','FACTORY125_SYNTH_CLOCK clk_fpga_0 8.000','FACTORY125_SYNTH_CLOCK clk_fpga_3 24.000','EBAZ28_FACTORY125_SYNTH_ONLY_COMPLETE')) {
    if ($Text -notmatch ('(?m)^' + [regex]::Escape($Marker) + '(?:\s|$)')) { throw "STOP: missing actual result $Marker" }
}
$Work = Join-Path $Root ('RT125_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: directory exists: $Work" }
$Reports = Join-Path $Work 'reports'
$Evidence = Join-Path $Reports 'synth_evidence'
New-Item -ItemType Directory -Force $Evidence | Out-Null
foreach ($Name in $Expected.Keys) {
    $Dst = Join-Path $Evidence $Name
    Copy-Item -LiteralPath (Join-Path $OriginalReports $Name) -Destination $Dst
    if ((Get-FileHash -LiteralPath $Dst -Algorithm SHA256).Hash -ne $Expected[$Name]) { throw "STOP: evidence copy mismatch: $Name" }
}
$Before = (Get-FileHash -LiteralPath $OriginalDcp -Algorithm SHA256).Hash
$Copy = Join-Path $Work 'ebaz28_factory125_synth_input.dcp'
Copy-Item -LiteralPath $OriginalDcp -Destination $Copy
if ((Get-FileHash -LiteralPath $Copy -Algorithm SHA256).Hash -ne $Before) { throw 'STOP: DCP copy SHA256 mismatch' }
$Before | Set-Content -LiteralPath (Join-Path $Reports 'input_dcp_sha256.txt') -Encoding ascii
@(
    'branch=FACTORY_125'
    "source=$Source"
    "work=$Work"
    'FCLK0_HZ=125000000'
    'FCLK3_HZ=41666668'
    'FCLK0_PERIOD_NS=8.000'
    'FCLK3_PERIOD_NS=24.000'
    'reviewed_synth_archive_sha256=9afcac363061f942a7d0ba457517ce53f421a6da0708fdc754c37579265ab3e6'
    "input_dcp_sha256=$Before"
    'input_dcp_hash_scope=LOCAL_COPY_AND_ORIGINAL_INTEGRITY_NOT_INDEPENDENT_DCP_REVIEW'
    'scope=ROUTE_ONLY'
    'ooc_clock_warning=GPIO_10ns_TOP_8ns_REVIEW_REQUIRED'
    'hardware_approval=NO'
    'bitstream_approval=NO'
) | Set-Content -LiteralPath (Join-Path $Reports 'build_manifest.txt') -Encoding utf8
# Preserve the actual GPIO OOC clock constraint if generated in the source tree.
# Read/copy only; never modify vendor constraints.
$Ooc = @(Get-ChildItem -LiteralPath (Join-Path $Source 'ps7_reference') -Recurse -File -Filter '*ebaz28_axi_gpio*_ooc.xdc')
$OocLines = @()
$i = 0
foreach ($File in $Ooc) {
    $i++
    $Dst = Join-Path $Evidence ('gpio_ooc_' + $i + '.xdc')
    Copy-Item -LiteralPath $File.FullName -Destination $Dst
    $OocLines += "$($File.FullName) -> $Dst SHA256=$((Get-FileHash -LiteralPath $Dst -Algorithm SHA256).Hash)"
}
if ($OocLines.Count -eq 0) { $OocLines = @('No matching GPIO OOC XDC found in source copy; warning remains open.') }
$OocLines | Set-Content -LiteralPath (Join-Path $Reports 'gpio_ooc_evidence.txt') -Encoding utf8
Write-Host "INPUT DCP SHA256: $Before"
$RC = -1
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log "$Reports\route.log" -source $Tcl -tclargs $Copy $Reports
    $RC = $LASTEXITCODE
} finally {
    Pop-Location
    if ((Get-FileHash -LiteralPath $OriginalDcp -Algorithm SHA256).Hash -ne $Before) { throw 'STOP: original synthesized checkpoint changed' }
    Write-Host 'ORIGINAL SYNTH DCP HASH UNCHANGED'
    Write-Host "REPORTS: $Reports"
    Write-Host "VIVADO EXIT CODE: $RC"
    $DcpHashes = foreach ($File in @(Get-ChildItem -LiteralPath $Reports -File -Filter '*.dcp')) {
        "$((Get-FileHash -LiteralPath $File.FullName -Algorithm SHA256).Hash)  $($File.Name)"
    }
    if ($DcpHashes) { $DcpHashes | Set-Content -LiteralPath (Join-Path $Reports 'output_dcp_sha256.txt') -Encoding ascii }
    $Archive = Join-Path $Root ((Split-Path $Work -Leaf) + '_Reports.zip')
    if (Test-Path -LiteralPath $Archive) { throw "STOP: archive exists: $Archive" }
    $Items = @(Get-ChildItem -LiteralPath $Reports -Force | Where-Object Extension -ne '.dcp' | ForEach-Object FullName)
    Compress-Archive -LiteralPath $Items -DestinationPath $Archive
    Write-Host "REPORT ARCHIVE: $Archive"
    Write-Host "ARCHIVE SHA256: $((Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash)"
}
if ($RC -ne 0) { throw 'STOP: inspect archived implementation reports' }
if ((Get-Content -LiteralPath (Join-Path $Reports 'route.log') -Raw) -notmatch '(?m)^EBAZ28_FACTORY125_ROUTE_ONLY_COMPLETE(?:\s|$)') {
    throw 'STOP: factory125 route completion marker absent'
}
Write-Host 'ROUTE ONLY. FULL STA / DRC / OOC REVIEW REQUIRED. BITSTREAM AND HARDWARE APPROVAL: NO.'
