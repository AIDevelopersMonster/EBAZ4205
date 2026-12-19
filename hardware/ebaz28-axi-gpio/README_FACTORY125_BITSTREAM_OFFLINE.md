# EBAZ-28.2R — FACTORY_125 — offline BIT candidate

> **2026-12-19 update:** this exact workflow completed in Vivado 2025.2.1, exit 0. The resulting BIT was separately hash-checked and passed a limited U-Boot PCAP/AXI GPIO hardware test. See [FACTORY_125 report](../../docs/EBAZ-28.2R_FACTORY125_UART_PCAP_AXI_GPIO_RU.md). This script remains offline-only; its original manifest is not blanket hardware approval. Do not rerun merely to reproduce the already built candidate.

## Scope

Offline workflow in the EBAZ4205 repo. Does not replace the 50/25 MHz scripts.
Source route report archive: RT125_20261219_100827_360_Reports.zip
SHA-256: 8c73f4d03d604dc85925eb153b326d9ae643ecb050b3d0856dc9bba0a6c7167e.
The observed route report passes setup, hold, and pulse-width checks (WNS 1.335 ns,
WHS 0.050 ns, WPWS 3.020 ns) and routes 1043/1043 routable nets.

The routed checkpoint itself was not supplied; local SHA-256 must match
the value in its route-stage manifest. A fresh timing/route/methodology/DRC
check on the copied DCP is mandatory before write_bitstream. No programming,
PCAP transfer, boot configuration modification, or storage access is performed.

## Add to repository and run (Windows, PowerShell)

```powershell
Set-Location C:\GitHub\EBAZ4205
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw "Git pull failed" }
pwsh -NoProfile -ExecutionPolicy Bypass -File .\hardware\ebaz28-axi-gpio\Start-Factory125-Bitstream-Candidate.ps1 -Source "C:\E28\RT125_20261219_100827_360" -OfflineCandidateOnly
```

Upload only the new C:\E28\BT125_*_Reports.zip for review. Keep the candidate
BIT and DCP private. If an offline result fails, stop and supply the report
archive if generated. Never program a device as part of this step.

## Verification of the scripts

The plain Tcl report guard has been tested using the supplied route reports
and eight deliberate report mutations, as well as five route flag cases.
14 cases passed. The review is tied to exact report bytes and exact timing
results; any difference requires another review. The Tcl/Vivado and PowerShell
entry points require verification in the actual Windows/Vivado environment.
No actual bitstream was generated or hardware tested during package preparation.
