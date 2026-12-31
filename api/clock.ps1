# Export four strips of eight illustrated times plus midnight for the panel.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore, WindowsBase
$root = [IO.Path]::GetFullPath("$PSScriptRoot/../artwork")
$dir = [IO.Directory]::CreateDirectory("$root/evening")
$images = foreach ($slot in 0..32) {
    $time = [TimeSpan]::FromMinutes(960 + 15*$slot)
    $label = $time.ToString('hh\:mm')
    $file = 'ui-'+$label.Replace(':','')+'.png'
    if ($slot % 8 -eq 0) {
        $id = $time.ToString('hh')
        $sheet = [Windows.Media.Imaging.BitmapFrame]::Create([uri]"$root/evening-src/$id.png")
    }
    if ($slot -eq 32) {
        $src = $sheet
    } else {
        $w = $sheet.PixelWidth / 4
        $h = $sheet.PixelHeight / 2
        $x = [int](($slot % 4)*$w)+2
        $y = [int]([math]::Floor(($slot % 8)/4)*$h)+2
        $rect = [Windows.Int32Rect]::new($x,$y,([int]$w-4),([int]$h-4))
        $src = [Windows.Media.Imaging.CroppedBitmap]::new($sheet,$rect)
    }
    $scale = [Windows.Media.ScaleTransform]::new((480/$src.PixelWidth),(800/$src.PixelHeight))
    $res = [Windows.Media.Imaging.TransformedBitmap]::new($src,$scale)
    $gray = [Windows.Media.Imaging.FormatConvertedBitmap]::new($res,[Windows.Media.PixelFormats]::Gray8,$null,0)
    $encoder = [Windows.Media.Imaging.PngBitmapEncoder]::new()
    $encoder.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($gray))
    $out = [IO.File]::Create("$dir/$file")
    try { $encoder.Save($out) } finally { $out.Dispose() }
    [ordered]@{file=$file;sample_time=$label}
}
$json = [ordered]@{mode='clock';interval_seconds=900;images=$images} | ConvertTo-Json -Depth 4
[IO.File]::WriteAllText("$dir/playlist.json",$json)
