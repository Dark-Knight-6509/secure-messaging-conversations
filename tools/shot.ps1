# Capture a device screenshot into the evidence folder.
#   .\shot.ps1 -Name 01-welcome [-Device emulator-5554]
# cmd is used for the redirect because PowerShell's pipeline mangles the
# raw PNG bytes coming back from "adb exec-out".
param(
    [Parameter(Mandatory=$true)][string]$Name,
    [string]$Device = "emulator-5554",
    [int]$DelayMs = 0
)
. D:\SecureMessagingProject\env.ps1
if ($DelayMs -gt 0) { Start-Sleep -Milliseconds $DelayMs }
$dir = "D:\SecureMessagingProject\evidence\screenshots"
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
$out = Join-Path $dir "$Name.png"
cmd /c "`"$ADB`" -s $Device exec-out screencap -p > `"$out`"" | Out-Null
$f = Get-Item $out -ErrorAction SilentlyContinue
if ($f -and $f.Length -gt 1000) {
    "SHOT  $Name.png  ($([math]::Round($f.Length/1KB,0)) KB)"
} else {
    "FAIL  $Name.png  (empty capture)"
}
