# =====================================================================
#  Lightweight UI automation helpers for the Conversations walkthrough.
#  Elements are located from the uiautomator view hierarchy (exact bounds)
#  rather than by guessing pixel coordinates, so the walkthrough is
#  reproducible across screen sizes and app versions.
# =====================================================================
. D:\SecureMessagingProject\env.ps1
$script:DEV = "emulator-5554"

function Set-UiDevice([string]$d) { $script:DEV = $d }

function Get-UiDump {
    $local = "D:\SecureMessagingProject\evidence\ui.xml"
    & $ADB -s $script:DEV shell uiautomator dump /sdcard/ui.xml 2>$null | Out-Null
    & $ADB -s $script:DEV pull /sdcard/ui.xml $local 2>$null | Out-Null
    if (Test-Path $local) { return [xml](Get-Content $local -Raw -Encoding UTF8) }
    return $null
}

function Get-UiNode {
    param([string]$Text, [string]$ResourceId, [string]$Class, [string]$Desc, [switch]$Contains)
    $xml = Get-UiDump
    if (-not $xml) { return $null }
    $nodes = $xml.SelectNodes("//node")
    foreach ($n in $nodes) {
        $ok = $true
        if ($Text) {
            if ($Contains) { if ($n.text -notlike "*$Text*") { $ok = $false } }
            else { if ($n.text -ne $Text) { $ok = $false } }
        }
        if ($ok -and $ResourceId) { if ($n.'resource-id' -notlike "*$ResourceId") { $ok = $false } }
        if ($ok -and $Class)      { if ($n.class -ne $Class) { $ok = $false } }
        if ($ok -and $Desc)       { if ($n.'content-desc' -notlike "*$Desc*") { $ok = $false } }
        if ($ok) { return $n }
    }
    return $null
}

function Get-NodeCenter($node) {
    if (-not $node) { return $null }
    if ($node.bounds -match '\[(\d+),(\d+)\]\[(\d+),(\d+)\]') {
        return @{ x = [int](([int]$matches[1] + [int]$matches[3]) / 2)
                  y = [int](([int]$matches[2] + [int]$matches[4]) / 2) }
    }
    return $null
}

function Invoke-UiTap {
    param([string]$Text, [string]$ResourceId, [string]$Desc, [switch]$Contains, [int]$WaitMs = 1500)
    $n = Get-UiNode -Text $Text -ResourceId $ResourceId -Desc $Desc -Contains:$Contains
    if (-not $n) { Write-Output "  TAP FAIL: no node matching text='$Text' id='$ResourceId' desc='$Desc'"; return $false }
    $c = Get-NodeCenter $n
    & $ADB -s $script:DEV shell input tap $c.x $c.y 2>$null | Out-Null
    Write-Output "  tapped '$(if($Text){$Text}else{$ResourceId}{$Desc})' at ($($c.x),$($c.y))"
    Start-Sleep -Milliseconds $WaitMs
    return $true
}

function Invoke-UiType {
    param([string]$Value, [int]$WaitMs = 800)
    # adb input text needs shell-safe escaping
    $esc = $Value -replace ' ', '%s' -replace '([&<>()|^])', '\$1'
    & $ADB -s $script:DEV shell input text "$esc" 2>$null | Out-Null
    Start-Sleep -Milliseconds $WaitMs
}

function Invoke-UiKey([string]$Key) {
    & $ADB -s $script:DEV shell input keyevent $Key 2>$null | Out-Null
    Start-Sleep -Milliseconds 600
}

function Save-Shot([string]$Name) {
    & powershell -NoProfile -File "D:\SecureMessagingProject\tools\shot.ps1" -Name $Name -Device $script:DEV
}

function Show-UiTexts([int]$Max = 40) {
    $xml = Get-UiDump
    if (-not $xml) { Write-Output "  (no dump)"; return }
    $i = 0
    foreach ($n in $xml.SelectNodes("//node")) {
        if ($n.text -and $n.text.Trim()) {
            Write-Output ("   text='{0}'  id='{1}'  bounds={2}" -f $n.text, $n.'resource-id', $n.bounds)
            $i++; if ($i -ge $Max) { break }
        }
    }
}
