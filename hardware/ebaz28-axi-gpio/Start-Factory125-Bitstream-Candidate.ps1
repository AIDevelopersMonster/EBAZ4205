# EBAZ-28.2R FACTORY_125: only generate a private offline bitstream candidate.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Source,
    [switch]$OfflineCandidateOnly,
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
if (-not $OfflineCandidateOnly) { throw 'STOP: explicitly specify -OfflineCandidateOnly; no hardware approval' }
$Source = (Resolve-Path -LiteralPath $Source).Path
if ($Source -ne 'C:\E28\RT125_20261219_100827_360') { throw 'STOP: require reviewed route directory' }
$OriginalReports = Join-Path $Source 'reports'
$OriginalDcp = Join-Path $OriginalReports 'ebaz28_routed_candidate.dcp'
$Tcl = Join-Path $PSScriptRoot 'write_factory125_gpio_bitstream_candidate.tcl'
$Guard = Join-Path $PSScriptRoot 'factory125_bitstream_report_guard.tcl'
$ExpectedDcp = 'FD8FF48879E7017D747B85AE2A18F0636B44A050503A179CA8D2C0353D4ACB77'
$ReviewedArchive = '8c73f4d03d604dc85925eb153b326d9ae643ecb050b3d0856dc9bba0a6c7167e'
$Expected = [ordered]@{
    'build_manifest.txt' = '895d273c322320bd3e5d2f7e3cda1b237b3c1e3c2607727100db98f0f3dd6585'
    'gpio_ooc_evidence.txt' = '40ef5dd29002ea0193118e8e9a321c9d9d568fd3681d60ce143347c9dc2dd3f2'
    'input_dcp_sha256.txt' = '79864ded74a0e72ea8b5fe23a5c5e0d4be0075bbe80bf4409cdf409ee4b38036'
    'output_dcp_sha256.txt' = '8180edf5caecc4b0febbdd93a2f79e08d5f9086dcdaa9ad56b0f30f814eec412'
    'route_check_timing.rpt' = '27c92afbdc28a6412cfad8387321a3d9aa1896c3cd33c49369011d8c3d616bc0'
    'route_clock_interaction.rpt' = 'f1e1bbac01559d16aa2da2ead62924f38f9c0c45f40d9889d9e326d1b3e0e28f'
    'route_clocks.rpt' = '03e2afec6cd8aebe37a0fa8b8b3d2ec5ef9db9ab0983eef835c6f7a3020d48fa'
    'route_drc.rpt' = '8f495fad67c058f0c70005f69d47593a1433e0aab009ded83a01f2010b38a87f'
    'route_io.rpt' = '75560d9c373c4d4c2ae9f3f197c360babe03a8604fdec3859b281c9d0f49620e'
    'route_methodology.rpt' = '1b7c94ed23e861a838f431c2ad0f519a722f2270d92f772b5c8703ff4bedda6f'
    'route_status.rpt' = '7ab0e59bb32042208d49ddc6241278b6f7be6bb2bece97f8eb92297abbe8ec96'
    'route_timing_summary.rpt' = '6a444efb0417def805726fb6c9e5bdaa9c97e525f1088f4046c510de3f866074'
    'route_utilization_hier.rpt' = 'a795c2b8c75bc43488b36ff4bd7518ad1f53029cb9532ecb8f3ad80b97684355'
    'route_utilization.rpt' = '22b48792931ad777fe3a1f4f86209b0b891d188a749645a5899a1db17e9c9129'
    'route.log' = 'b5b69e1e487f68755a198330f1594bcbecc48444af78e5b9fd19cb8e6d1a17b6'
}
function Assert-Hash([string]$File, [string]$ExpectedHash) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
    if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $ExpectedHash) {
        throw "STOP: SHA256 mismatch: $File"
    }
}
foreach ($File in @($Tcl, $Guard, $VivadoPath)) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
}
Assert-Hash $OriginalDcp $ExpectedDcp
foreach ($Name in $Expected.Keys) { Assert-Hash (Join-Path $OriginalReports $Name) $Expected[$Name] }
$Work = Join-Path 'C:\E28' ('BT125_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: existing work directory: $Work" }
$Reports = Join-Path $Work 'reports'
New-Item -ItemType Directory -Path $Reports | Out-Null
$Copy = Join-Path $Work 'ebaz28_factory125_routed_input.dcp'
Copy-Item -LiteralPath $OriginalDcp -Destination $Copy
Assert-Hash $Copy $ExpectedDcp
$ExpectedDcp | Set-Content -LiteralPath (Join-Path $Reports 'input_dcp_sha256.txt') -Encoding ascii
'OFFLINE CANDIDATE ONLY. DO NOT PROGRAM. No board, NAND or other programming operation is approved.' | Set-Content -LiteralPath (Join-Path $Reports 'NOT_APPROVED_FOR_PROGRAMMING.txt') -Encoding ascii
$Log = Join-Path $Reports 'bitstream.log'
$Zip = $Work + '_Reports.zip'
$BitPath = Join-Path $Reports 'ebaz28_factory125_gpio_OFFLINE_ONLY.bit'
$RC = 'NOT_RUN'
$Status = 'FAILED'
$BitHash = 'UNACCEPTED'
$BitBytes = 0
$Failure = $null
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log $Log -source $Tcl -tclargs $Copy $Reports OFFLINE_CANDIDATE_ONLY
    $RC = $LASTEXITCODE
    if ($RC -ne 0) { throw "STOP: Vivado exit code $RC" }
    if ((Get-Content -LiteralPath $Log -Raw) -notmatch '(?m)^EBAZ28_FACTORY125_BITSTREAM_CANDIDATE_COMPLETE(?:\s|$)') {
        throw 'STOP: completion marker absent'
    }
    $Bit = Get-Item -LiteralPath $BitPath
    if ($Bit.Length -le 0) { throw 'STOP: bitstream missing or empty' }
    $BitBytes = $Bit.Length
    $BitHash = (Get-FileHash -LiteralPath $BitPath -Algorithm SHA256).Hash
    Assert-Hash $OriginalDcp $ExpectedDcp
    Assert-Hash $Copy $ExpectedDcp
    foreach ($Name in $Expected.Keys) { Assert-Hash (Join-Path $OriginalReports $Name) $Expected[$Name] }
    $Status = 'OFFLINE_CANDIDATE_COMPLETE'
} catch {
    $Failure = $_
    $BitHash = 'UNACCEPTED'
    $BitBytes = 0
} finally {
    Pop-Location
}
@(
    'BRANCH=FACTORY_125'
    "STATUS=$Status"
    "VIVADO_EXIT_CODE=$RC"
    "REVIEWED_ROUTE_ARCHIVE_SHA256=$ReviewedArchive"
    "INPUT_DCP_SHA256=$ExpectedDcp"
    'DCP_HASH_SCOPE=LOCAL_COPY_AND_ORIGINAL_INTEGRITY'
    "BITSTREAM_SHA256=$BitHash"
    "BITSTREAM_BYTES=$BitBytes"
    'HARDWARE_APPROVAL=NO'
    'SCOPE=OFFLINE_CANDIDATE_ONLY'
) | Set-Content -LiteralPath (Join-Path $Reports 'candidate_manifest.txt') -Encoding ascii
# Explicit allowlist; never export the .bit, .dcp, .xdc, or any other vendor files.
$Names = @(
    'pre_bit_route_status.rpt', 'pre_bit_clocks.rpt', 'pre_bit_clock_interaction.rpt',
    'pre_bit_drc.rpt', 'pre_bit_methodology.rpt', 'pre_bit_timing_summary.rpt',
    'pre_bit_check_timing.rpt', 'bitstream.log', 'candidate_manifest.txt',
    'input_dcp_sha256.txt', 'NOT_APPROVED_FOR_PROGRAMMING.txt'
)
$Paths = @(foreach ($Name in $Names) {
    $P = Join-Path $Reports $Name
    if (Test-Path -LiteralPath $P -PathType Leaf) { $P }
})
Compress-Archive -LiteralPath $Paths -DestinationPath $Zip
Write-Host "REPORTS: $Zip"
Write-Host "STATUS: $Status"
Write-Host "VIVADO EXIT CODE: $RC"
Write-Host 'HARDWARE APPROVAL: NO'
if ($null -ne $Failure) { throw $Failure }
Write-Host "OFFLINE BITSTREAM: $BitPath"
Write-Host "BITSTREAM BYTES: $BitBytes"
Write-Host "BITSTREAM SHA256: $BitHash"
