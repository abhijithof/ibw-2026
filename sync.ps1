# Re-copy code + sources from the original project folders. Dry run: .\sync.ps1   Copy: .\sync.ps1 -Run
param([switch]$Run, [string]$Dest = $PSScriptRoot)
$H = $env:USERPROFILE
$layout = [ordered]@{
  'video'  = 'ibw-reel-generator','ibw-spiderverse','ibw-kol-compilation','ibw-session-videos','ibw-interview-sekar','riverside-edit'
  'print'  = 'ibw-entry-branding','ibw-pillars','ibw-photo-op','binance-arch','japap-kiosk','ibw-card-display','ibw-badge','print-audit'
  'social' = 'ibw-speaker-posts','ibw-creator-winners','ibw-podcast-hosts','ibw-sponsors-post'
  'decks'  = 'ibw-opening-deck','ibw-deck-style','partners-svg'
  'tools'  = 'ibw-pip-generator','ibw-figma-sorter','ibw-platform-prototype','ibw-floor-maps'
}
$badDirs = 'node_modules','.git','work','out','outputs','renders','render','frames','.venv','venv','dfenv','env','target','__pycache__','.next','dist','build','models','cache','.cache','tmp','temp','cand','test','shots','superseded','photos','cutouts','research','ref','render','masktest'
$badExt  = '.mp4','.mov','.mkv','.wav','.mp3','.m4a','.aac','.flac','.webm','.avi','.npy','.pyc','.log','.pkl','.pt','.onnx','.safetensors','.zip','.7z','.exe','.dll','.pyd','.tmp'
$maxBytes = 25MB
$report = @()
foreach ($cat in $layout.Keys) {
  foreach ($proj in $layout[$cat]) {
    $src = "$H\$proj"; if (-not (Test-Path $src)) { "MISSING $proj"; continue }
    $venvRoots = Get-ChildItem $src -Recurse -Filter pyvenv.cfg -File -Force -ErrorAction SilentlyContinue | ForEach-Object { $_.DirectoryName + '\' }
    $files = Get-ChildItem $src -Recurse -File -Force -ErrorAction SilentlyContinue | Where-Object {
      $rel = $_.FullName.Substring($src.Length + 1)
      $parts = $rel.Split('\'); $dirs = $parts[0..($parts.Count - 2)]
      $ok = $_.Length -le $maxBytes -and ($badExt -notcontains $_.Extension.ToLower()) -and -not ($dirs | Where-Object { $badDirs -contains $_.ToLower() })
      if ($ok) { foreach ($v in $venvRoots) { if ($_.FullName.StartsWith($v)) { $ok = $false; break } } }
      $ok
    }
    $bytes = ($files | Measure-Object Length -Sum).Sum
    $report += [pscustomobject]@{Cat=$cat; Project=$proj; Files=$files.Count; MB=[math]::Round($bytes/1MB,1)}
    if ($Run) {
      foreach ($f in $files) {
        $rel = $f.FullName.Substring($src.Length + 1)
        $dst = Join-Path "$Dest\$cat\$proj" $rel
        New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
        Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
      }
    }
  }
}
$report | Format-Table -AutoSize | Out-String
"TOTAL: $(($report | Measure-Object Files -Sum).Sum) files, $([math]::Round(($report | Measure-Object MB -Sum).Sum)) MB"



