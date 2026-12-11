# Web copy of an old map scan: JPEG, at most 4200 px wide, quality 82 (PIL is not installed on every machine).
#   powershell -File tools\oldmap_webcopy.ps1 <original> <out.jpg>
param([string]$src, [string]$out, [int]$max = 4200)
Add-Type -AssemblyName System.Drawing
$im = [System.Drawing.Image]::FromFile($src)
$W = [Math]::Min($max, $im.Width); $H = [int]($im.Height * $W / $im.Width)
$bmp = New-Object System.Drawing.Bitmap $W, $H
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.Clear([System.Drawing.Color]::White)
$g.DrawImage($im, 0, 0, $W, $H)
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$p = New-Object System.Drawing.Imaging.EncoderParameters(1)
$p.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]82)
$bmp.Save($out, $enc, $p)
"$($im.Width)x$($im.Height) -> ${W}x$H"
$g.Dispose(); $bmp.Dispose(); $im.Dispose()
