# LifeGuard installer for Windows.
# Usage (PowerShell): the one line command from the install guide (it downloads this file and runs it).
# Uses 'return' instead of 'exit' so a failure does not close the PowerShell window.
$ErrorActionPreference = 'Stop'
# The release manifest: a page that names the current version and the Drive id of its zip.
$Manifest = 'https://docs.google.com/document/d/1jGcYL1U15lzB7lGnzX1LDvAculKpBcrfDZihvcSzXfA/export?format=txt'
$Dest = if ($env:LIFEGUARD_DIR) { $env:LIFEGUARD_DIR } else { Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'LifeGuard' }

# 1. Python 3.9 or newer (the py launcher first, then python)
$Py = $null
foreach ($name in 'py', 'python') {
  $cmd = Get-Command $name -ErrorAction SilentlyContinue
  if ($cmd) {
    try {
      & $cmd.Source -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" *> $null
      if ($LASTEXITCODE -eq 0) { $Py = $cmd.Source; break }
    } catch { }
  }
}
if (-not $Py) {
  Write-Host 'LifeGuard needs Python 3.9 or newer. Install it from https://www.python.org/downloads/ (tick "Add python.exe to PATH") and run this command again.'
  return
}

# 2. Never overwrite an existing LifeGuard
if (Test-Path (Join-Path $Dest '.lifeguard')) {
  Write-Host "LifeGuard is already installed in $Dest. To update it: cd `"$Dest`"; py .lifeguard/lg.py update"
  return
}

# 3. Download the latest version (no git needed). LIFEGUARD_ZIP points to a local zip for testing.
$Tmp = Join-Path $env:TEMP ('lifeguard-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $Tmp | Out-Null
try {
  $Zip = Join-Path $Tmp 'sb.zip'
  if ($env:LIFEGUARD_ZIP) {
    Copy-Item $env:LIFEGUARD_ZIP $Zip
  } else {
    Write-Host 'Downloading LifeGuard...'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $Text = (Invoke-WebRequest $Manifest -UseBasicParsing).Content
    if ($Text -is [byte[]]) { $Text = [Text.Encoding]::UTF8.GetString($Text) }
    if ($Text -notmatch 'zip:\s*([A-Za-z0-9_-]{20,})') { Write-Host 'Could not read the release information. Check your internet connection and try again.'; return }
    $ZipId = $Matches[1]
    Invoke-WebRequest "https://drive.usercontent.google.com/download?id=$ZipId&export=download&confirm=t" -OutFile $Zip -UseBasicParsing
  }
  Expand-Archive $Zip -DestinationPath $Tmp
  $Src = (Get-ChildItem $Tmp -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'engine') } | Select-Object -First 1).FullName
  if (-not $Src) { Write-Host 'The download failed. Check your internet connection and try again.'; return }

  # 4. Build the folder
  $Sb = Join-Path $Dest '.lifeguard'
  New-Item -ItemType Directory -Force -Path $Dest, $Sb, (Join-Path $Dest '.agents\skills'), (Join-Path $Dest '.claude\skills') | Out-Null
  Get-ChildItem -Force (Join-Path $Src 'template') | Copy-Item -Destination $Dest -Recurse -Force
  Get-ChildItem -Force (Join-Path $Src 'engine') | Copy-Item -Destination $Sb -Recurse -Force
  foreach ($f in 'AGENTS.md', 'CLAUDE.md', 'GEMINI.md') { Copy-Item (Join-Path $Src $f) $Dest -Force }
  Get-ChildItem -Force (Join-Path $Src '.agents\skills') | Copy-Item -Destination (Join-Path $Dest '.agents\skills') -Recurse -Force
  Get-ChildItem -Force (Join-Path $Src '.agents\skills') | Copy-Item -Destination (Join-Path $Dest '.claude\skills') -Recurse -Force
  Copy-Item (Join-Path $Sb 'taxonomy.template.md') (Join-Path $Sb 'taxonomy.md')
  Copy-Item (Join-Path $Sb 'config.template.json') (Join-Path $Sb 'config.json')
}
finally {
  Remove-Item $Tmp -Recurse -Force -ErrorAction SilentlyContinue
}

# 5. Python packages (PDF text, page images, note checks, time zones)
try { & $Py -m pip install --user --quiet pyyaml pypdf pypdfium2 pillow tzdata } catch { Write-Host 'Could not install the Python packages. LifeGuard''s first chat will show how.' }

# 6. Health check
Push-Location $Dest
try { & $Py .lifeguard\lg.py env } catch { }
Pop-Location

Write-Host "LifeGuard is installed in: $Dest"
Write-Host 'Next: open this folder in Obsidian (Open folder as vault, then Trust author and enable plugins). The dashboard opens with a link to the settings page.'
if (-not $env:LIFEGUARD_NO_OPEN) { Invoke-Item $Dest }
