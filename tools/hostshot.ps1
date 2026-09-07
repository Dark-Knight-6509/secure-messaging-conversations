# =====================================================================
#  Capture a screenshot of a host application window (Wireshark, MobSF,
#  Burp) into the evidence folder. Device screenshots use shot.ps1;
#  this is its host-side counterpart.
#
#    .\hostshot.ps1 -Name 40-wireshark-overview [-WindowTitle Wireshark]
#
#  If -WindowTitle matches a visible window it is brought to the
#  foreground and only its client rectangle is captured; otherwise the
#  whole virtual screen is captured.
# =====================================================================
param(
    [Parameter(Mandatory=$true)][string]$Name,
    [string]$WindowTitle = "",
    [int]$DelayMs = 1200
)

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

if (-not ([System.Management.Automation.PSTypeName]'Win32Shot').Type) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32Shot {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
}

$dir = "D:\SecureMessagingProject\evidence\screenshots"
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
$out = Join-Path $dir "$Name.png"

$rect = $null
if ($WindowTitle) {
    $proc = Get-Process | Where-Object { $_.MainWindowTitle -like "*$WindowTitle*" -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if ($proc) {
        [void][Win32Shot]::ShowWindow($proc.MainWindowHandle, 3)   # SW_MAXIMIZE
        [void][Win32Shot]::SetForegroundWindow($proc.MainWindowHandle)
        Start-Sleep -Milliseconds $DelayMs
        $r = New-Object Win32Shot+RECT
        if ([Win32Shot]::GetWindowRect($proc.MainWindowHandle, [ref]$r)) {
            $rect = New-Object System.Drawing.Rectangle $r.Left, $r.Top, ($r.Right - $r.Left), ($r.Bottom - $r.Top)
        }
        Write-Output "  window: '$($proc.MainWindowTitle)'"
    } else {
        Write-Output "  no window matching '$WindowTitle' - capturing full screen"
        Start-Sleep -Milliseconds $DelayMs
    }
}

if (-not $rect) { $rect = [System.Windows.Forms.SystemInformation]::VirtualScreen }

$bmp = New-Object System.Drawing.Bitmap $rect.Width, $rect.Height
$gfx = [System.Drawing.Graphics]::FromImage($bmp)
$gfx.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bmp.Size)
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
$gfx.Dispose(); $bmp.Dispose()

$f = Get-Item $out
"HOSTSHOT  $Name.png  ($([math]::Round($f.Length/1KB,0)) KB, $($rect.Width)x$($rect.Height))"
