# EBAZ-28.2: READ-ONLY Windows Vivado and project preflight.
# Does not install software, call Vivado implementation, program board or write NAND.
$ErrorActionPreference = 'Stop'
Write-Host '=== EBAZ-28.2 VIVADO HOST INVENTORY ==='
Write-Host "Computer: $env:COMPUTERNAME"
Write-Host "User home: $HOME"
$resolved = @()
$cmd = Get-Command vivado -ErrorAction SilentlyContinue
if ($cmd) { $resolved += $cmd.Source }
foreach ($root in @('C:\Xilinx\Vivado','D:\Xilinx\Vivado','C:\AMD\Vivado','D:\AMD\Vivado')) {
    if (Test-Path -LiteralPath $root) {
        $resolved += @(Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            Join-Path $_.FullName 'bin\vivado.bat'
        } | Where-Object { Test-Path -LiteralPath $_ })
    }
}
foreach ($root in @('C:\AMDDesign','D:\AMDDesign')) {
    if (Test-Path -LiteralPath $root) {
        $resolved += @(Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            Join-Path $_.FullName 'Vivado\bin\vivado.bat'
        } | Where-Object { Test-Path -LiteralPath $_ })
    }
}
$resolved = @($resolved | Where-Object { $_ } | Sort-Object -Unique)
if ($resolved.Count -gt 0) {
    Write-Host 'VIVADO_EXECUTABLES_FOUND:'
    foreach ($p in $resolved) { Write-Host "  $p" }
} else {
    Write-Host 'VIVADO_NOT_FOUND_IN_STANDARD_LOCATIONS'
}
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Write-Host 'REQUIRED_GPIO_SOURCES:'
foreach ($file in @('hardware\ebaz28-axi-gpio\add_axi_gpio_to_ps7.tcl',
                   'hardware\ebaz28-axi-gpio\build_existing_ps7.tcl',
                   'hardware\ebaz28-axi-gpio\ebaz28_leds_reference.xdc')) {
    $full = Join-Path $root $file
    Write-Host "  $(if (Test-Path -LiteralPath $full) { 'PRESENT' } else { 'MISSING' }): $full"
}
Write-Host 'EXISTING_VERIFIED_PS7_PROJECT:'
if ($env:EBAZ28_PROJECT_XPR) {
    Write-Host "  XPR=$env:EBAZ28_PROJECT_XPR"
    Write-Host "  Exists=$(Test-Path -LiteralPath $env:EBAZ28_PROJECT_XPR)"
} else {
    Write-Host '  NOT_SPECIFIED: set EBAZ28_PROJECT_XPR to a separate TEST copy of trusted Vivado project'
}
if ($env:EBAZ28_BD_FILE) {
    Write-Host "  BD=$env:EBAZ28_BD_FILE"
    Write-Host "  Exists=$(Test-Path -LiteralPath $env:EBAZ28_BD_FILE)"
} else {
    Write-Host '  NOT_SPECIFIED: set EBAZ28_BD_FILE to corresponding trusted PS7 block design .bd'
}
Write-Host 'EBAZ28_VIVADO_HOST_INVENTORY_PASS (READ ONLY; BUILD AND BOARD NOT VERIFIED)'
