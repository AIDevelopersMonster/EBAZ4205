# EBAZ-28.3C: generate experimental BIT from the reviewed local routed checkpoint.
[CmdletBinding()]
param([string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat')
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$Source = 'C:\E28\ER125_20261219_182344_859'
$OriginalDcp = Join-Path $Source 'ps7_reference\ps7_reference.runs\impl_1\ps7_reference_bd_wrapper_routed.dcp'
$Tcl = Join-Path $PSScriptRoot 'write_eth125_test_bit.tcl'
$ReviewedArchive = '656C8D04B05CD56A9032AC12DAB855149DD8D4AFEF818D16D5BC7851EB83CBF9'
$Expected = [ordered]@{
    'build_manifest.txt' = '57096C7B49358CF81B4D06E89AF149652B2AD03473183ED142F0013D867CED0C'
    'ps7_before.tcllist' = 'EF2C883B6C1424EDF41DE5CF32FCA93D8CD280E330E2D08A5E773F3D66583F73'
    'ps7_after.tcllist' = 'EF2C883B6C1424EDF41DE5CF32FCA93D8CD280E330E2D08A5E773F3D66583F73'
    'ps7_before.tcllist.diff' = 'E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855'
    'ps7_after.tcllist.diff' = 'E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855'
    'bd_after.txt' = 'E55F513E2561BA56BE5F2F79F54BDB2E85B7A5BAA4E9B805F74D56DB7B2D6C5B'
    'eth125_mii_crystal.xdc' = '9A8ED15DB69475294495DB28C02D5FFB8D7B44B00459B35AF222D03A999F37B4'
    'route_io.rpt' = '1612322D5D4A345A50EDFDAB623C45A459A70CF8186A5E0D630E86112038E0AC'
    'route_clocks.rpt' = '2FF8C53089AC9CBCA9B00A39C51ED74BB4BD75A7155C5FE6C14947BF3844865B'
    'route_clock_interaction.rpt' = 'A48261B3827977001171AD2AB72375AC091A14058983F17B6E8D7DD1BFC0A6F5'
    'route_status.rpt' = '703C54E453AEC1CAA3390784D8EF98754A12E97B9708A6020D68193B57CA2DCF'
    'route_drc.rpt' = '3327FB155ABF53E5A54FB38EC3671327BF1DBFF8C5BA8EEA20DF20FAD95BDEB9'
    'route_timing_summary.rpt' = '41330EF134490FCE46E90E5D05FF92290E104350A1B4BA5BA0F2ED35B03374BE'
    'route_check_timing.rpt' = 'F3A8E374F4810BFA3DBC8E5983EB155DAB5ABB2B01A61E68975E815E8F910F95'
    'ethernet_route.log' = '334ABAFFF3B90C208C7C0524B6166AB0C412BAA8B1C01487958E9911C9B7E925'
}
function Assert-Hash([string]$File, [string]$Hash) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "MISSING: $File" }
    if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $Hash) { throw "STOP: SHA256 mismatch: $File" }
}
foreach ($Name in $Expected.Keys) { Assert-Hash (Join-Path $Source "reports\$Name") $Expected[$Name] }
foreach ($F in @($OriginalDcp,$Tcl,$VivadoPath)) { if (-not (Test-Path -LiteralPath $F -PathType Leaf)) { throw "MISSING: $F" } }
$DcpHash = (Get-FileHash -LiteralPath $OriginalDcp -Algorithm SHA256).Hash
$Work = Join-Path 'C:\E28' ('EB125_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw "STOP: output already exists" }
$Reports = Join-Path $Work 'reports'
New-Item -ItemType Directory -Path $Reports | Out-Null
$Copy = Join-Path $Work 'eth125_routed_input.dcp'
Copy-Item -LiteralPath $OriginalDcp -Destination $Copy
Assert-Hash $Copy $DcpHash
$Log = Join-Path $Reports 'bitstream.log'
$BitPath = Join-Path $Reports 'ebaz28_eth125_mii_TEST.bit'
$Status = 'FAILED'
$RC = 'NOT_RUN'
$BitHash = 'UNACCEPTED'
$BitBytes = 0
$Crc = 'UNACCEPTED'
$Failure = $null
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log $Log -source $Tcl -tclargs $Copy $Reports
    $RC = $LASTEXITCODE
    if ($RC -ne 0) { throw "STOP: Vivado exit code $RC" }
    if ((Get-Content -LiteralPath $Log -Raw) -notmatch '(?m)^EBAZ28_ETH125_TEST_BIT_COMPLETE(?:\s|$)') { throw 'STOP: completion marker absent' }
    $BitBytes = (Get-Item -LiteralPath $BitPath).Length
    if ($BitBytes -le 0) { throw 'STOP: empty bitstream' }
    $BitHash = (Get-FileHash -LiteralPath $BitPath -Algorithm SHA256).Hash
    # Standard CRC32/ISO-HDLC as used by U-Boot crc32 and zlib.
    if (-not ('EbazEthCrc32' -as [type])) {
        Add-Type -TypeDefinition @'
public static class EbazEthCrc32 {
 public static uint Compute(byte[] a) {
  uint c=0xffffffffu;
  foreach(byte b in a) {
   c ^= b;
   for(int i=0;i<8;i++) c=(c&1u)!=0 ? (c>>1)^0xedb88320u : c>>1;
  }
  return c^0xffffffffu;
 }
}
'@
    }
    if (('{0:x8}' -f [EbazEthCrc32]::Compute([Text.Encoding]::ASCII.GetBytes('123456789'))) -ne 'cbf43926') { throw 'STOP: CRC self-test failed' }
    $Crc = '{0:x8}' -f [EbazEthCrc32]::Compute([IO.File]::ReadAllBytes($BitPath))
    Assert-Hash $OriginalDcp $DcpHash
    Assert-Hash $Copy $DcpHash
    foreach ($Name in $Expected.Keys) { Assert-Hash (Join-Path $Source "reports\$Name") $Expected[$Name] }
    $Status = 'TEST_BIT_COMPLETE'
} catch { $Failure = $_ } finally { Pop-Location }
@("SOURCE=$Source","WORK=$Work","STATUS=$Status","VIVADO_EXIT_CODE=$RC","REVIEWED_ROUTE_ARCHIVE_SHA256=$ReviewedArchive","LOCAL_DCP_SHA256=$DcpHash",'DCP_HASH_SCOPE=LOCAL_COPY_AND_ORIGINAL_ONLY',"BITSTREAM_SHA256=$BitHash","BITSTREAM_BYTES=$BitBytes","BITSTREAM_CRC32=$Crc",'EXTERNAL_MII_TIMING=UNVERIFIED','HARDWARE_TEST=NOT_RUN','SCOPE=EXPERIMENTAL_BIT_ONLY') | Set-Content -LiteralPath (Join-Path $Reports 'candidate_manifest.txt') -Encoding ascii
$Names = @('pre_bit_route_status.rpt','pre_bit_clocks.rpt','pre_bit_io.rpt','pre_bit_drc.rpt','pre_bit_methodology.rpt','pre_bit_timing_summary.rpt','pre_bit_check_timing.rpt','bitstream.log','candidate_manifest.txt')
$Paths = @(foreach ($Name in $Names) { $P = Join-Path $Reports $Name; if (Test-Path -LiteralPath $P -PathType Leaf) { $P } })
$Zip = $Work + '_Reports.zip'
Compress-Archive -LiteralPath $Paths -DestinationPath $Zip
Write-Host "REPORTS: $Zip"
Write-Host "STATUS: $Status"
if ($null -ne $Failure) { throw $Failure }
Write-Host "TEST BIT: $BitPath"
Write-Host "BYTES: $BitBytes (hex 0x$('{0:x}' -f $BitBytes))"
Write-Host "CRC32: $Crc"
Write-Host "SHA256: $BitHash"
