# Export every slide of the deck to PNG via PowerPoint COM, so the layout
# can be reviewed without opening the file by hand.
#   .\export-deck-png.ps1 [-Pptx <path>] [-OutDir <dir>] [-Width 1600]
param(
    [string]$Pptx   = "D:\SecureMessagingProject\docs\Secure-Messaging-Conversations.pptx",
    [string]$OutDir = "D:\SecureMessagingProject\artifacts\deck-png",
    [int]$Width     = 1600,
    [int]$Height    = 900
)

if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Force $OutDir | Out-Null }
Get-ChildItem $OutDir -Filter "*.png" -ErrorAction SilentlyContinue | Remove-Item -Force

$pp = New-Object -ComObject PowerPoint.Application
$pp.Visible = [Microsoft.Office.Core.MsoTriState]::msoTrue
try {
    # Open(path, ReadOnly, Untitled, WithWindow)
    $pres = $pp.Presentations.Open($Pptx, -1, 0, 0)
    $n = $pres.Slides.Count
    Write-Output "slides: $n"
    for ($i = 1; $i -le $n; $i++) {
        $f = Join-Path $OutDir ("slide-{0:D2}.png" -f $i)
        $pres.Slides.Item($i).Export($f, "PNG", $Width, $Height)
    }
    $pres.Close()
    Write-Output "exported to $OutDir"
} finally {
    $pp.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($pp) | Out-Null
}
Get-ChildItem $OutDir -Filter "*.png" | Measure-Object | ForEach-Object { "png files: $($_.Count)" }
