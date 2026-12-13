# Generate only a private offline bitstream candidate from the reviewed routed DCP.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [switch]$OfflineCandidateOnly,
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat',
    [string]$WorkRoot = 'C:\E28'
)
$ErrorActionPreference = 'Stop'
if (-not $OfflineCandidateOnly) { throw 'STOP: explicitly specify -OfflineCandidateOnly; this is not hardware approval' }
$Source = (Resolve-Path -LiteralPath $Source).Path
$OriginalReports = Join-Path $Source 'reports'
$OriginalDcp = Join-Path $OriginalReports 'ebaz28_routed_candidate.dcp'
$Tcl = Join-Path $PSScriptRoot 'write_gpio_bitstream_candidate.tcl'
$Log = Join-Path $OriginalReports 'route.log'
$Expected = [ordered]@{
    'route_check_timing.rpt'     = '6a56f147f6ff6e7f2b5d96e48172fdc9f0f932255ac5f3207d4a67cc808bac53'
    'route_clock_interaction.rpt' = 'a063ac33805eaf3d75f047dab6bf265daff77c300dd57675a407f9eab04a84a4'
    'route_clocks.rpt'           = '0d55e14921e9232b324c8f9795212a0f93d931237c6b93e7e5c4d18705486731'
    'route_drc.rpt'              = '4f9f05e68abdead9dfd06c7d827f4bf6727741d77daa3dddb69b63fe72890fa8'
    'route_io.rpt'               = 'c941817f2f2b430526e2493ab991e16dba6a4e95764aa1816dd0df9711f34a80'
    'route_methodology.rpt'      = '12f3da59735a71d1645fb8f9d66bd89ae32a8acb0aa7c91080d07c33b95ee49b'
    'route_status.rpt'           = '031a596363cac2598716e50a17a414cac3f6c67ff16da4cee5655e75a76c4d40'
    'route_timing_summary.rpt'   = 'c56232ad43d892787e5d052fce73d6424eac76b195533946ca6140fe7ff94f6f'
    'route_utilization_hier.rpt' = '21460e988a5da5f59761391bd1899870eb96b8f570e3f0ced4fcee950731f14a'
    'route_utilization.rpt'      = '20dbde9c6721ea3aa91ff6e1734bb82ec49ad3a5da9c90821b3640e79a6f2225'
}
foreach ($File in @($OriginalDcp, $Log, $Tcl, $VivadoPath, (Join-Path $PSScriptRoot 'route_guard.tcl'), (Join-Path $PSScriptRoot 'bitstream_report_guard.tcl'))) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
if ((Get-Content -LiteralPath $Log -Raw) -notmatch '(?m)^EBAZ28_ROUTE_ONLY_COMPLETE(?:\s|$)') { throw 'STOP: original route.log lacks completion marker' }
foreach ($Name in $Expected.Keys) {
    $Hash = (Get-FileHash -LiteralPath (Join-Path $OriginalReports $Name) -Algorithm SHA256).Hash
    if ($Hash -ne $Expected[$Name]) { throw "STOP: report differs from reviewed bytes: $Name" }
}
$Work = Join-Path $WorkRoot ('BT_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: work directory exists: $Work" }
$Reports = Join-Path $Work 'reports'
$Evidence = Join-Path $Work 'route_evidence'
New-Item -ItemType Directory -Force $Reports, $Evidence | Out-Null
foreach ($Name in $Expected.Keys) {
    $Dst = Join-Path $Evidence $Name
    Copy-Item -LiteralPath (Join-Path $OriginalReports $Name) -Destination $Dst
    if ((Get-FileHash -LiteralPath $Dst -Algorithm SHA256).Hash -ne $Expected[$Name]) { throw "STOP: evidence copy mismatch: $Name" }
}
Copy-Item -LiteralPath $Log -Destination $Evidence
$Before = (Get-FileHash -LiteralPath $OriginalDcp -Algorithm SHA256).Hash
$Copy = Join-Path $Work 'ebaz28_routed_input.dcp'
Copy-Item -LiteralPath $OriginalDcp -Destination $Copy
if ((Get-FileHash -LiteralPath $Copy -Algorithm SHA256).Hash -ne $Before) { throw 'STOP: DCP copy hash mismatch' }
$Before | Set-Content -LiteralPath (Join-Path $Reports 'input_dcp_sha256.txt') -Encoding ascii
'OFFLINE CANDIDATE ONLY. DO NOT PROGRAM. Board IO/PS7/DDR/MIO, DTB and cold recovery are pending.' | Set-Content -LiteralPath (Join-Path $Reports 'NOT_APPROVED_FOR_PROGRAMMING.txt') -Encoding ascii
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log "$Reports\bitstream.log" -source $Tcl -tclargs $Copy $Reports OFFLINE_CANDIDATE_ONLY
    $RC = $LASTEXITCODE
} finally {
    Pop-Location
    if ((Get-FileHash -LiteralPath $OriginalDcp -Algorithm SHA256).Hash -ne $Before) { throw 'STOP: original routed checkpoint changed' }
}
Write-Host "REPORTS: $Reports"
Write-Host "VIVADO EXIT CODE: $RC"
if ($RC -ne 0) { throw "STOP: inspect $Reports\bitstream.log; any output is unaccepted" }
if ((Get-Content -LiteralPath (Join-Path $Reports 'bitstream.log') -Raw) -notmatch '(?m)^EBAZ28_BITSTREAM_CANDIDATE_COMPLETE(?:\s|$)') { throw 'STOP: candidate completion marker absent' }
$Bit = Get-Item -LiteralPath (Join-Path $Reports 'ebaz28_gpio_OFFLINE_ONLY.bit')
if ($Bit.Length -le 0) { throw 'STOP: empty bitstream' }
$BitHash = (Get-FileHash -LiteralPath $Bit.FullName -Algorithm SHA256).Hash
@("INPUT_DCP_SHA256=$Before", "BITSTREAM_SHA256=$BitHash", "BITSTREAM_BYTES=$($Bit.Length)", 'HARDWARE_APPROVAL=NO') | Set-Content -LiteralPath (Join-Path $Reports 'candidate_manifest.txt') -Encoding ascii
Write-Host "BITSTREAM: $($Bit.FullName)"
Write-Host "BITSTREAM BYTES: $($Bit.Length)"
Write-Host "BITSTREAM SHA256: $BitHash"
Write-Host 'HARDWARE APPROVAL: NO'
