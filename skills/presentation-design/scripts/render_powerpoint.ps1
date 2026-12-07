param(
    [Parameter(Mandatory = $true)][string] $InputPath,
    [Parameter(Mandatory = $true)][string] $OutputDirectory
)
$ErrorActionPreference = 'Stop'
$alreadyRunning = [bool](Get-Process -Name POWERPNT -ErrorAction SilentlyContinue)
$powerPoint = New-Object -ComObject PowerPoint.Application
$deck = $null
try {
    $deck = $powerPoint.Presentations.Open($InputPath, -1, 0, 0)
    $width = 1280
    $height = [int][Math]::Round($width * $deck.PageSetup.SlideHeight / $deck.PageSetup.SlideWidth)
    for ($index = 1; $index -le $deck.Slides.Count; $index++) {
        $output = Join-Path $OutputDirectory ('slide-{0:000}.png' -f $index)
        $deck.Slides.Item($index).Export($output, 'PNG', $width, $height)
    }
} finally {
    if ($null -ne $deck) {
        try { $deck.Close() } finally { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($deck) }
    }
    try {
        if (!$alreadyRunning -and $powerPoint.Presentations.Count -eq 0) { $powerPoint.Quit() }
    } finally {
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($powerPoint)
    }
}
