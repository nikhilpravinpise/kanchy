# Makes the footer photo: the middle square of any picture, turned upright, saved small.
# Prints the new file's name. The older copy is removed only once the new one is written.
param([Parameter(Mandatory)][string]$Source, [Parameter(Mandatory)][string]$Folder, [int]$Size = 88)
$ErrorActionPreference = 'Stop'
try {
  foreach ($name in 'PresentationCore', 'WindowsBase') { [void][Reflection.Assembly]::LoadWithPartialName($name) }

  $stream = [IO.File]::OpenRead($Source)
  try { $picture = [Windows.Media.Imaging.BitmapDecoder]::Create($stream, 'None', 'OnLoad').Frames[0] }
  finally { $stream.Dispose() }

  # Phones store photos sideways and note the turn in EXIF.
  $orientation = 1
  try { $noted = $picture.Metadata.GetQuery('/app1/ifd/{ushort=274}'); if ($noted) { $orientation = [int]$noted } } catch {}
  if ($orientation -in 2, 4, 5, 7) {
    $picture = New-Object Windows.Media.Imaging.TransformedBitmap $picture, (New-Object Windows.Media.ScaleTransform -1, 1)
  }
  $angle = @{ 3 = 180; 4 = 180; 5 = 270; 6 = 90; 7 = 90; 8 = 270 }[$orientation]
  if ($angle) {
    $picture = New-Object Windows.Media.Imaging.TransformedBitmap $picture, (New-Object Windows.Media.RotateTransform $angle)
  }

  $side = [Math]::Min($picture.PixelWidth, $picture.PixelHeight)
  $middle = New-Object Windows.Int32Rect ([int](($picture.PixelWidth - $side) / 2)), ([int](($picture.PixelHeight - $side) / 2)), $side, $side
  $square = New-Object Windows.Media.Imaging.CroppedBitmap $picture, $middle

  $visual = New-Object Windows.Media.DrawingVisual
  [Windows.Media.RenderOptions]::SetBitmapScalingMode($visual, 'HighQuality')
  $drawing = $visual.RenderOpen()
  $drawing.DrawImage($square, (New-Object Windows.Rect 0, 0, $Size, $Size))
  $drawing.Close()
  $small = New-Object Windows.Media.Imaging.RenderTargetBitmap $Size, $Size, 96, 96, ([Windows.Media.PixelFormats]::Pbgra32)
  $small.Render($visual)
  $png = New-Object Windows.Media.Imaging.PngBitmapEncoder
  $png.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($small))

  # A new name each time: Herdr keeps a picture it has already loaded under the old one.
  [void][IO.Directory]::CreateDirectory($Folder)
  $new = "avatar-$([DateTime]::UtcNow.Ticks).png"
  $out = [IO.File]::Create([IO.Path]::Combine($Folder, $new))
  try { $png.Save($out) } finally { $out.Dispose() }
  foreach ($old in [IO.Directory]::GetFiles($Folder, 'avatar-*.png')) {
    if ([IO.Path]::GetFileName($old) -ne $new) { [IO.File]::Delete($old) }
  }
  $new
} catch {
  [Console]::Error.WriteLine($_.Exception.Message)
  exit 1
}
