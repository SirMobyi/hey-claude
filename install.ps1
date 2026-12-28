# Installs Hey Claude for the current Windows user, or updates it. Nothing needs administrator rights.
#   .\install.ps1                    install or update
#   .\install.ps1 -Wake "Hey Nova"   choose the wake phrase
#   .\install.ps1 -City Pune         default city for weather
#   .\install.ps1 -NoOpen            don't start it afterwards
#   .\install.ps1 -Uninstall         remove everything it installed
# If Windows blocks the script: powershell -ExecutionPolicy Bypass -File install.ps1
param([string]$Wake, [string]$City, [switch]$NoOpen, [switch]$Uninstall)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'      # the progress bar makes downloads many times slower

$Engine = Join-Path $env:LOCALAPPDATA 'Hey Claude'
$Python = Join-Path $Engine '.venv\Scripts\python.exe'
$Shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'Hey Claude.lnk'
$RunKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'

function Step($text) { Write-Host "==> $text" }
function Fail($text) { Write-Host "Stopped: $text"; exit 1 }
function Check($text) { if ($LASTEXITCODE -ne 0) { Fail $text } }
function Get-Verified($url, $path, $sha) {
  if ((Test-Path $path) -and (Get-FileHash $path).Hash -eq $sha) { return }
  Write-Host "    $(Split-Path $path -Leaf)"
  $download = "$path.download"
  foreach ($try in 1..5) {
    try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 60 $url -OutFile $download; break }
    catch { if ($try -eq 5) { Fail "couldn't download $url" }; Start-Sleep 2 }
  }
  if ((Get-FileHash $download).Hash -ne $sha) { Remove-Item $download; Fail "$(Split-Path $path -Leaf) didn't match its checksum." }
  Move-Item -Force $download $path
}
function Stop-HeyClaude {
  Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -and $_.CommandLine -and $_.Name -like 'python*' -and
      ($_.CommandLine -like "*$Engine*tray.pyw*" -or $_.CommandLine -like "*$Engine*assistant.py*") } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Start-Sleep 1
}

if ($Uninstall) {
  Stop-HeyClaude
  Remove-ItemProperty $RunKey 'Hey Claude' -ErrorAction SilentlyContinue
  foreach ($item in $Shortcut, $Engine) { if (Test-Path $item) { Remove-Item -Recurse -Force $item } }
  Write-Host 'Hey Claude is removed.'
  exit 0
}

Step 'Checking this PC'
if ([Environment]::OSVersion.Version.Build -lt 17763) { Fail 'Hey Claude needs Windows 10 version 1809 or later.' }
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { Fail 'Hey Claude needs a PC with an Intel or AMD processor (64-bit).' }
if (-not (Test-Path "$env:SystemRoot\System32\msvcp140.dll")) {
  Fail "Microsoft's Visual C++ runtime is missing. Run: winget install Microsoft.VCRedist.2015+.x64" }
$env:Path = "$env:Path;$HOME\.local\bin;$env:APPDATA\npm"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { Fail 'uv is missing. Run: winget install astral-sh.uv   then open a new terminal.' }
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) { Fail 'Claude Code is missing. See https://code.claude.com/docs' }
$signedIn = ((cmd /c 'claude auth status 2>nul') -join '') -match '"loggedIn":\s*true'

Step 'Installing the speech tools (the first time downloads about 700 MB)'
Stop-HeyClaude
$new = -not (Test-Path $Python)
New-Item -ItemType Directory -Force (Join-Path $Engine 'models') | Out-Null
if ($new) { uv venv -q --python 3.12 (Join-Path $Engine '.venv'); Check "Python 3.12 couldn't be installed." }
uv pip install -q --python $Python -r "$PSScriptRoot\requirements-windows.txt"; Check "the speech tools couldn't be installed."
$Shared = Join-Path $Engine '.venv\Lib\site-packages\openwakeword\resources\models'
New-Item -ItemType Directory -Force $Shared | Out-Null
Get-Verified 'https://huggingface.co/gdiamos/hey-claude/resolve/0dea8e4d7c7814a8f6d6168e41bff70f7d8858e6/hey_claude.onnx' "$Engine\models\hey_claude.onnx" 'FE44A8D9C90F55B15B833ED63B97C6BE1567D7A77129DD4E0E5FA3F73B23A8B4'
$Files = 'https://github.com/dscripka/openWakeWord/releases/download/v0.5.1'
Get-Verified "$Files/melspectrogram.onnx" "$Shared\melspectrogram.onnx" 'BA2B0E0F8B7B875369A2C89CB13360FF53BAC436F2895CCED9F479FA65EB176F'
Get-Verified "$Files/embedding_model.onnx" "$Shared\embedding_model.onnx" '70D164290C1D095D1D4EE149BC5E00543250A7316B59F31D056CFF7BD3075C1F'
Get-Verified "$Files/silero_vad.onnx" "$Shared\silero_vad.onnx" 'A35EBF52FD3CE5F1469B2A36158DBA761BC47B973EA3382B3186CA15B1F5AF28'
Copy-Item -Force "$PSScriptRoot\assistant.py", "$PSScriptRoot\windows.py", "$PSScriptRoot\app\tray.pyw" $Engine
$Assistant = Join-Path $Engine 'assistant.py'

Write-Host '    speech recognition, the largest part'
& $Python $Assistant --download; Check "the speech recognition model couldn't be downloaded. Run this again to carry on."
if ($City) { & $Python $Assistant --set city $City; Check "the city couldn't be saved." }
if ($Wake) { & $Python $Assistant "--set-wake=$Wake"; Check 'choose another wake phrase and run this again.' }

$Pythonw = Join-Path $Engine '.venv\Scripts\pythonw.exe'
$link = (New-Object -ComObject WScript.Shell).CreateShortcut($Shortcut)
$link.TargetPath = $Pythonw; $link.Arguments = "`"$Engine\tray.pyw`""; $link.WorkingDirectory = $Engine; $link.Save()
if ($new) {      # once, so switching it off sticks
  if (-not (Test-Path $RunKey)) { New-Item -Force $RunKey | Out-Null }      # missing until something first starts at login
  New-ItemProperty -Force $RunKey -Name 'Hey Claude' -Value "`"$Pythonw`" `"$Engine\tray.pyw`"" | Out-Null
}
if (-not $NoOpen) { Start-Process $Pythonw "`"$Engine\tray.pyw`"" -WorkingDirectory $Engine }

Step 'Done'
if (-not $NoOpen) { Write-Host 'Look for the sound wave icon near the clock. It may be behind the ^ arrow.' }
if (-not $signedIn) { Write-Host "Claude Code isn't signed in yet. Run: claude   then sign in." }
& $Python -c "import sys; sys.path.insert(0, sys.argv[1]); import windows; sys.exit(windows.speaker('Echo') is None)" $Engine
if ($LASTEXITCODE -ne 0) { Write-Host 'No Echo is connected. Say "Alexa, pair", then add it in Settings > Bluetooth & devices.' }
exit 0
