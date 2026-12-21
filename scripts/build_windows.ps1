param([switch]$TestInstall)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
function Assert-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
python -m pip install -r requirements-build.txt
Assert-Exit
$env:QT_QPA_PLATFORM = 'offscreen'
python -m unittest discover -s tests -v
Assert-Exit
python -m PyInstaller --noconfirm --clean --onedir --windowed --name NexaPage `
  --icon nexapage/assets/icon.ico --add-data "nexapage/assets:nexapage/assets" main.py
Assert-Exit
$process = Start-Process -FilePath ".\dist\NexaPage\NexaPage.exe" -ArgumentList "--smoke-test" -PassThru -Wait
if ($process.ExitCode -ne 0) { throw "Packaged smoke test failed: $($process.ExitCode)" }
Copy-Item LICENSE dist/NexaPage/LICENSE.txt
Copy-Item nexapage/assets/THIRD_PARTY_NOTICES.txt dist/NexaPage/
$version = (python -c "from nexapage import __version__; print(__version__)").Trim()
$zip = "dist/NexaPage-$version-Windows-x64.zip"
Compress-Archive -Path dist/NexaPage -DestinationPath $zip -Force
Get-FileHash $zip -Algorithm SHA256 | Format-List
Write-Host "Created $zip (unsigned development build)"
& "$PSScriptRoot/build_windows_installer.ps1" -Payload "dist/NexaPage" -Version $version -OutputDirectory "dist" -TestInstall:$TestInstall
