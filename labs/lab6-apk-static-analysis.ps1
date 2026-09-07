# =====================================================================
#  LAB 6 - STATIC SECURITY ANALYSIS OF THE BUILT APK
#  Project Task: mobile app vulnerability assessment
#
#  Uses the Android SDK's own tooling (aapt2, apkanalyzer, apksigner)
#  rather than a hosted scanner, so every finding can be reproduced
#  offline from the APK we built ourselves.
# =====================================================================
. D:\SecureMessagingProject\env.ps1
$BT   = "$env:ANDROID_HOME\build-tools\36.0.0"
$AAPT = "$BT\aapt2.exe"
$SIGN = "$BT\apksigner.bat"
$ANALYZE = "$env:ANDROID_HOME\cmdline-tools\latest\bin\apkanalyzer.bat"
$APK  = "D:\SecureMessagingProject\src\Conversations\build\outputs\apk\conversationsFree\debug\eu.siacs.conversations-2.20.1-conversations-free-x86_64-debug.apk"
$WORK = "D:\SecureMessagingProject\evidence\apk-analysis"
New-Item -ItemType Directory -Force $WORK | Out-Null

function Rule($t) { Write-Output ""; Write-Output ("=" * 72); Write-Output "  $t"; Write-Output ("=" * 72) }

Write-Output "############################################################"
Write-Output "#  LAB 6 : APK STATIC SECURITY ANALYSIS"
Write-Output "#  APK  : $(Split-Path $APK -Leaf)"
Write-Output "#  Size : $([math]::Round((Get-Item $APK).Length/1MB,1)) MB"
Write-Output "#  SHA256: $((Get-FileHash $APK -Algorithm SHA256).Hash)"
Write-Output "############################################################"

# ---------------------------------------------------------------------
Rule "[1] MANIFEST SECURITY FLAGS"
cmd /c "`"$AAPT`" dump xmltree --file AndroidManifest.xml `"$APK`" > `"$WORK\manifest.txt`" 2> nul"
$mani = Get-Content "$WORK\manifest.txt" -Raw

function Flag($name, $pattern, $goodWhen) {
    $found = $mani -match $pattern
    $val = if ($found) { $matches[1] } else { "(absent)" }
    $verdict = if ($val -eq $goodWhen -or ($val -eq "(absent)" -and $goodWhen -eq "(absent)")) { "OK  " } else { "NOTE" }
    Write-Output ("   {0}  {1,-34} = {2}" -f $verdict, $name, $val)
}
Flag "android:debuggable"          'android:debuggable\(0x[0-9a-f]+\)=\(type 0x12\)(0x[0-9a-f]+)' "0xffffffff"
Flag "android:allowBackup"         'android:allowBackup\(0x[0-9a-f]+\)=\(type 0x12\)(0x[0-9a-f]+)' "0x0"
Flag "android:usesCleartextTraffic" 'android:usesCleartextTraffic\(0x[0-9a-f]+\)=\(type 0x12\)(0x[0-9a-f]+)' "0x0"
Write-Output ""
Write-Output "   networkSecurityConfig present : $(if ($mani -match 'networkSecurityConfig') { 'YES' } else { 'NO' })"
Write-Output "   NOTE: this is a *debug* build, so android:debuggable=true is expected."
Write-Output "         A release build must be re-checked before any distribution."

# ---------------------------------------------------------------------
Rule "[2] REQUESTED PERMISSIONS"
cmd /c "`"$AAPT`" dump permissions `"$APK`" > `"$WORK\permissions.txt`" 2> nul"
$perms = Get-Content "$WORK\permissions.txt" | Where-Object { $_ -match "uses-permission" } |
         ForEach-Object { ($_ -replace ".*name='([^']+)'.*", '$1') }
Write-Output "   total: $($perms.Count)"
$dangerous = @(
  "android.permission.RECORD_AUDIO","android.permission.CAMERA",
  "android.permission.READ_CONTACTS","android.permission.WRITE_CONTACTS",
  "android.permission.ACCESS_FINE_LOCATION","android.permission.ACCESS_COARSE_LOCATION",
  "android.permission.READ_EXTERNAL_STORAGE","android.permission.WRITE_EXTERNAL_STORAGE",
  "android.permission.POST_NOTIFICATIONS","android.permission.READ_PHONE_STATE"
)
Write-Output ""
Write-Output "   runtime-dangerous permissions requested:"
foreach ($p in $perms | Sort-Object) {
    if ($dangerous -contains $p) { Write-Output "     [D] $p" }
}
Write-Output ""
Write-Output "   all permissions:"
$perms | Sort-Object | ForEach-Object { Write-Output "         $_" }

# ---------------------------------------------------------------------
Rule "[3] EXPORTED COMPONENTS (attack surface)"
$exported = ([regex]::Matches($mani, 'android:exported\(0x[0-9a-f]+\)=\(type 0x12\)0xffffffff')).Count
Write-Output "   components explicitly exported : $exported"
Write-Output "   (each exported activity/service/receiver is reachable by any"
Write-Output "    other app on the device and must validate its own input)"

# ---------------------------------------------------------------------
Rule "[4] SIGNING"
cmd /c "`"$SIGN`" verify --print-certs -v `"$APK`" > `"$WORK\signing.txt`" 2>&1"
Get-Content "$WORK\signing.txt" | Where-Object { $_ -match "Verified using|Signer #1 certificate (DN|SHA-256)|Number of signers|WARNING" } |
    Select-Object -First 12 | ForEach-Object { "   $_" }

# ---------------------------------------------------------------------
Rule "[5] CRYPTO LIBRARIES BUNDLED IN THE APK"
cmd /c "`"$ANALYZE`" files list `"$APK`" > `"$WORK\files.txt`" 2> nul"
$files = Get-Content "$WORK\files.txt" -ErrorAction SilentlyContinue
foreach ($pat in @("conscrypt","bouncycastle|bcprov|bcmail","webrtc","signal|axolotl|curve25519")) {
    $hits = $files | Where-Object { $_ -match $pat } | Select-Object -First 3
    Write-Output ""
    Write-Output "   pattern '$pat':"
    if ($hits) { $hits | ForEach-Object { "         $_" } } else { "         (none found in file listing)" }
}

# ---------------------------------------------------------------------
Rule "[6] NATIVE LIBRARIES"
$files | Where-Object { $_ -match '\.so$' } | Select-Object -First 15 | ForEach-Object { "   $_" }

Write-Output ""
Write-Output "############ LAB 6 COMPLETE ############"
