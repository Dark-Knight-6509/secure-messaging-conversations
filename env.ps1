# ---------------------------------------------------------------
# Secure Messaging Project - environment bootstrap
# Dot-source this at the start of every shell:  . D:\SecureMessagingProject\env.ps1
# All tooling is user-scope / portable: no administrator rights required.
# ---------------------------------------------------------------
$PROJ                  = "D:\SecureMessagingProject"
# Conversations 2.20.1 sets sourceCompatibility = Java 21, so the build JDK must be >= 21.
# JDK 17 is kept alongside only as a fallback for older Android tooling.
$env:JAVA_HOME         = "$PROJ\tools\jdk21\jdk-21.0.12.1+1"
$JAVA17_HOME           = "$PROJ\tools\jdk\jdk-17.0.20.1+1"
$env:ANDROID_HOME      = "D:\Android\Sdk"
$env:ANDROID_SDK_ROOT  = $env:ANDROID_HOME
$env:ANDROID_AVD_HOME  = "D:\Android\avd"
$env:GRADLE_USER_HOME  = "$PROJ\tools\gradle-home"

$GIT     = "$PROJ\tools\git\cmd\git.exe"
$OPENSSL = "$PROJ\tools\git\usr\bin\openssl.exe"
$ADB     = "$env:ANDROID_HOME\platform-tools\adb.exe"
$EMU     = "$env:ANDROID_HOME\emulator\emulator.exe"
$SDKMGR  = "$env:ANDROID_HOME\cmdline-tools\latest\bin\sdkmanager.bat"
$AVDMGR  = "$env:ANDROID_HOME\cmdline-tools\latest\bin\avdmanager.bat"

$env:PATH = "$env:JAVA_HOME\bin;$PROJ\tools\git\cmd;$env:ANDROID_HOME\platform-tools;" +
            "$env:ANDROID_HOME\emulator;$env:ANDROID_HOME\cmdline-tools\latest\bin;$env:PATH"

# Evidence capture helper: every command's output is teed to the evidence log
function Save-Evidence {
    param([string]$Name, [string]$Text)
    $dir = "$PROJ\evidence\logs"
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
    $stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "=== $Name  ($stamp) ===`r`n$Text" | Out-File -FilePath "$dir\$Name.log" -Encoding utf8
}
