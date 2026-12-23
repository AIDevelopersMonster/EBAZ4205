# EBAZ-28.3A: logical Ethernet BD only, preserve verified FACTORY_125 source.
[CmdletBinding()]
param(
    [string]$Source = 'C:\E28\FC_20261214_045703_208',
    [string]$VivadoPath = 'C:\AMDDesign\2025.2.1\Vivado\bin\vivado.bat'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$Source = (Resolve-Path -LiteralPath $Source).Path
if ($Source -ne 'C:\E28\FC_20261214_045703_208') { throw 'STOP: require the reviewed FC reference' }
$XprRel = 'ps7_reference\ps7_reference.xpr'
$BdRel = 'ps7_reference\ps7_reference.srcs\sources_1\bd\ps7_reference_bd\ps7_reference_bd.bd'
$Snapshot = Join-Path $Source 'reports\factory_clock_after_validate.tcllist'
$Expected = 'EF2C883B6C1424EDF41DE5CF32FCA93D8CD280E330E2D08A5E773F3D66583F73'
$Tcl = Join-Path $PSScriptRoot 'prepare_factory125_ethernet_bd.tcl'
foreach ($F in @((Join-Path $Source $XprRel), (Join-Path $Source $BdRel), $Snapshot, $VivadoPath, $Tcl, (Join-Path $PSScriptRoot 'synth_factory125_gpio_bd.tcl'), (Join-Path $PSScriptRoot 'add_axi_gpio_to_ps7.tcl'), (Join-Path $PSScriptRoot 'gpio_clock_guard.tcl'))) {
    if (-not (Test-Path -LiteralPath $F -PathType Leaf)) { throw "MISSING: $F" }
}
if ((Get-FileHash -LiteralPath $Snapshot -Algorithm SHA256).Hash -ne $Expected) { throw 'STOP: PS snapshot mismatch' }
$Project = Join-Path $Source 'ps7_reference'
if (@(Get-ChildItem -LiteralPath $Project -Recurse -Force -Attributes ReparsePoint).Count -ne 0) { throw 'STOP: source project contains reparse points' }
$Hashes = @{}
foreach ($R in @($XprRel,$BdRel)) { $Hashes[$R] = (Get-FileHash -LiteralPath (Join-Path $Source $R) -Algorithm SHA256).Hash }
$Work = Join-Path 'C:\E28' ('ETH125_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
if (Test-Path -LiteralPath $Work) { throw 'STOP: output directory exists' }
$Reports = Join-Path $Work 'reports'
New-Item -ItemType Directory -Path $Reports | Out-Null
Copy-Item -LiteralPath $Project -Destination $Work -Recurse
if (@(Get-ChildItem -LiteralPath (Join-Path $Work 'ps7_reference') -Recurse -Force -Attributes ReparsePoint).Count -ne 0) { throw 'STOP: copy contains reparse points' }
foreach ($R in @($XprRel,$BdRel)) {
    if ((Get-FileHash -LiteralPath (Join-Path $Work $R) -Algorithm SHA256).Hash -ne $Hashes[$R]) { throw "STOP: copy mismatch $R" }
}
Copy-Item -LiteralPath $Snapshot -Destination $Reports
if ((Get-FileHash -LiteralPath (Join-Path $Reports 'factory_clock_after_validate.tcllist') -Algorithm SHA256).Hash -ne $Expected) { throw 'STOP: snapshot copy mismatch' }
$Hashes.GetEnumerator() | ForEach-Object { "$($_.Value)  $($_.Key)" } | Set-Content -LiteralPath (Join-Path $Reports 'original_hashes.txt') -Encoding ascii
$RC = 'NOT_RUN'
$Status = 'FAILED'
$Failure = $null
Push-Location $Work
try {
    & $VivadoPath -mode batch -nojournal -log "$Reports\ethernet_bd.log" -source $Tcl -tclargs (Join-Path $Work $XprRel) (Join-Path $Work $BdRel) $Reports
    $RC = $LASTEXITCODE
    if ($RC -ne 0) { throw "STOP: Vivado exit code $RC" }
    if ((Get-Content -LiteralPath (Join-Path $Reports 'ethernet_bd.log') -Raw) -notmatch '(?m)^EBAZ28_ETH125_BD_ONLY_COMPLETE(?:\s|$)') { throw 'STOP: completion marker absent' }
    $Status = 'BD_ONLY_COMPLETE'
} catch { $Failure = $_ } finally {
    Pop-Location
    foreach ($R in @($XprRel,$BdRel)) {
        if ((Get-FileHash -LiteralPath (Join-Path $Source $R) -Algorithm SHA256).Hash -ne $Hashes[$R]) {
            $Status = 'FAILED_ORIGINAL_CHANGED'
            $Failure = "STOP: original changed: $R"
        }
    }
}
@("SOURCE=$Source","WORK=$Work","STATUS=$Status","VIVADO_EXIT_CODE=$RC",'SCOPE=BD_ONLY','ETHERNET_XDC=NOT_ASSIGNED','HARDWARE_APPROVAL=NO') | Set-Content -LiteralPath (Join-Path $Reports 'build_manifest.txt') -Encoding ascii
$Zip = $Work + '_Reports.zip'
$Names = @('original_hashes.txt','factory_clock_after_validate.tcllist','ps7_before.tcllist','ps7_before.tcllist.diff','ps7_after.tcllist','ps7_after.tcllist.diff','bd_before.txt','bd_candidate_before_validate.txt','bd_after.txt','clock_wizard.txt','ethernet_bd.log','build_manifest.txt')
$Paths = @(foreach ($Name in $Names) { $P = Join-Path $Reports $Name; if (Test-Path -LiteralPath $P -PathType Leaf) { $P } })
Compress-Archive -LiteralPath $Paths -DestinationPath $Zip
Write-Host "REPORTS: $Zip"
Write-Host "STATUS: $Status"
if ($null -ne $Failure) { throw $Failure }
Write-Host 'BD ONLY. NO ETHERNET XDC, SYNTHESIS, ROUTE, BITSTREAM OR HARDWARE APPROVAL.'
