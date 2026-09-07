# =====================================================================
#  Build the final report by substituting placeholders in the HTML
#  template with real content:
#     {{IMG:<screenshot-name>}}  -> resized JPEG as a data: URI
#     {{LOG:<log-file-name>}}    -> HTML-escaped contents of an evidence log
#
#  Screenshots are downscaled so the whole report stays well under the
#  16 MB artifact limit while the certificate fingerprints stay legible.
# =====================================================================
Add-Type -AssemblyName System.Drawing

$SHOTS    = "D:\SecureMessagingProject\evidence\screenshots"
$LOGS     = "D:\SecureMessagingProject\evidence\logs"
$TEMPLATE = "D:\SecureMessagingProject\docs\report-template.html"
$OUT      = "D:\SecureMessagingProject\docs\security-report.html"
$TARGET_W = 560
$QUALITY  = 88

function Convert-ImageToDataUri([string]$path, [int]$targetWidth, [int]$quality) {
    $img = [System.Drawing.Image]::FromFile($path)
    try {
        $ratio = $targetWidth / $img.Width
        $w = $targetWidth
        $h = [int]($img.Height * $ratio)
        $bmp = New-Object System.Drawing.Bitmap($w, $h)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $g.SmoothingMode     = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
        $g.PixelOffsetMode   = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        $g.DrawImage($img, 0, 0, $w, $h)
        $g.Dispose()

        $codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() |
                 Where-Object { $_.MimeType -eq 'image/jpeg' }
        $ep = New-Object System.Drawing.Imaging.EncoderParameters(1)
        $ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter(
            [System.Drawing.Imaging.Encoder]::Quality, [long]$quality)

        $ms = New-Object System.IO.MemoryStream
        $bmp.Save($ms, $codec, $ep)
        $b64 = [Convert]::ToBase64String($ms.ToArray())
        $ms.Dispose(); $bmp.Dispose()
        return "data:image/jpeg;base64,$b64"
    } finally {
        $img.Dispose()
    }
}

function ConvertTo-HtmlText([string]$s) {
    return ($s -replace '&','&amp;' -replace '<','&lt;' -replace '>','&gt;')
}

if (-not (Test-Path $TEMPLATE)) { Write-Error "template not found: $TEMPLATE"; exit 1 }
$html = Get-Content $TEMPLATE -Raw -Encoding UTF8

# ---- images -----------------------------------------------------------
$imgMatches = [regex]::Matches($html, '\{\{IMG:([A-Za-z0-9_\-]+)\}\}')
$done = @{}
foreach ($m in $imgMatches) {
    $name = $m.Groups[1].Value
    if ($done.ContainsKey($name)) { continue }
    $p = Join-Path $SHOTS "$name.png"
    if (-not (Test-Path $p)) { Write-Output "  MISSING IMAGE: $name"; continue }
    $uri = Convert-ImageToDataUri $p $TARGET_W $QUALITY
    $html = $html.Replace("{{IMG:$name}}", $uri)
    $done[$name] = $true
    Write-Output ("  packed image {0,-34} {1,7:N0} KB" -f $name, ($uri.Length/1KB))
}

# ---- logs -------------------------------------------------------------
$logMatches = [regex]::Matches($html, '\{\{LOG:([A-Za-z0-9_\-\.]+)\}\}')
$doneL = @{}
foreach ($m in $logMatches) {
    $name = $m.Groups[1].Value
    if ($doneL.ContainsKey($name)) { continue }
    $p = Join-Path $LOGS $name
    if (-not (Test-Path $p)) { Write-Output "  MISSING LOG: $name"; continue }
    $txt = ConvertTo-HtmlText (Get-Content $p -Raw -Encoding UTF8)
    $html = $html.Replace("{{LOG:$name}}", $txt)
    $doneL[$name] = $true
    Write-Output ("  packed log   {0,-34} {1,7:N0} KB" -f $name, ($txt.Length/1KB))
}

[IO.File]::WriteAllText($OUT, $html, [Text.UTF8Encoding]::new($false))
$size = (Get-Item $OUT).Length
Write-Output ""
Write-Output ("  OUTPUT: $OUT")
Write-Output ("  SIZE  : {0:N2} MB   (artifact limit is 16 MB)" -f ($size/1MB))
if ($size -gt 15MB) { Write-Output "  WARNING: close to the limit - lower `$TARGET_W or `$QUALITY" }
