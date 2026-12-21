param(
    [Parameter(Mandatory=$true)][string]$Payload,
    [Parameter(Mandatory=$true)][ValidatePattern('^\d+\.\d+\.\d+$')][string]$Version,
    [string]$OutputDirectory = 'dist',
    [switch]$TestInstall
)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (-not $IsWindows -and $PSVersionTable.PSEdition -eq 'Core') { throw 'Use Windows to compile and test the installer.' }
$root = (Get-Location).Path
$source = (Resolve-Path $Payload).Path.TrimEnd('\')
foreach ($file in @('NexaPage.exe','LICENSE.txt','THIRD_PARTY_NOTICES.txt')) {
    if (-not (Test-Path (Join-Path $source $file) -PathType Leaf)) { throw "Incomplete bundle; missing $file" }
}
if (-not (Test-Path (Join-Path $source '_internal') -PathType Container)) { throw 'Expected complete PyInstaller onedir bundle.' }
New-Item -Path $OutputDirectory -ItemType Directory -Force | Out-Null
$output = (Resolve-Path $OutputDirectory).Path
$setupName = "NexaPage-$Version-Windows-x64-Setup.exe"
$setup = Join-Path $output $setupName
$checksumName = 'SHA256SUMS-Windows-Setup.txt'

function Find-MakeNsis {
    $cmd = Get-Command makensis.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($base in @(${env:ProgramFiles(x86)},$env:ProgramFiles)) {
        if ($base) {
            $candidate = Join-Path $base 'NSIS\makensis.exe'
            if (Test-Path $candidate) { return $candidate }
        }
    }
    return $null
}
$compiler = Find-MakeNsis
if (-not $compiler) {
    if ($env:GITHUB_ACTIONS -ne 'true') { throw 'Install NSIS 3.x first: choco install nsis -y' }
    choco install nsis --version=3.13.0 -y --no-progress
    if ($LASTEXITCODE -ne 0) { throw "NSIS installation failed ($LASTEXITCODE)." }
    $compiler = Find-MakeNsis
    if (-not $compiler) { throw 'NSIS compiler not found after installation.' }
}
& $compiler /VERSION
if ($LASTEXITCODE -ne 0) { throw 'Failed to query NSIS compiler.' }

# Create exact uninstall manifest; preserve unrecognised documents.
$manifest = Join-Path ([IO.Path]::GetTempPath()) ("nexapage-uninstall-" + [guid]::NewGuid().ToString() + '.nsh')
try {
    $lines = [System.Collections.Generic.List[string]]::new()
    Get-ChildItem -LiteralPath $source -Recurse -Force -File | ForEach-Object {
        $relative = $_.FullName.Substring($source.Length + 1)
        if ($relative -match '["$]') { throw "Unsupported character in payload filename: $relative" }
        if ($relative -ne 'NexaPage.exe') { $lines.Add(('Delete "$INSTDIR\{0}"' -f $relative)) }
    }
    Get-ChildItem -LiteralPath $source -Recurse -Force -Directory |
        Sort-Object { $_.FullName.Length } -Descending | ForEach-Object {
            $relative = $_.FullName.Substring($source.Length + 1)
            if ($relative -match '["$]') { throw "Unsupported character in payload directory: $relative" }
            $lines.Add(('RMDir "$INSTDIR\{0}"' -f $relative))
        }
    [IO.File]::WriteAllLines($manifest, $lines, [Text.UTF8Encoding]::new($true))
    $compilerArgs = @('/V2', "/DAPP_VERSION=$Version", "/DPAYLOAD=$source", "/DOUTPUT_EXE=$setup",
        "/DAPP_ICON=$(Join-Path $root 'nexapage/assets/icon.ico')", "/DUNINSTALL_LIST=$manifest",
        (Join-Path $root 'installer/NexaPage.nsi'))
    & $compiler @compilerArgs
    if ($LASTEXITCODE -ne 0) { throw "NSIS compilation failed ($LASTEXITCODE)." }
    if (-not (Test-Path $setup -PathType Leaf)) { throw 'Setup executable was not created.' }
} finally {
    Remove-Item -LiteralPath $manifest -Force -ErrorAction SilentlyContinue
}
$hash = (Get-FileHash -LiteralPath $setup -Algorithm SHA256).Hash.ToLowerInvariant()
[IO.File]::WriteAllText((Join-Path $output $checksumName), "$hash  $setupName" + [Environment]::NewLine, [Text.ASCIIEncoding]::new())
Write-Host "Created $setup"

if ($TestInstall) {
    if ($env:GITHUB_ACTIONS -ne 'true') { throw 'Installer lifecycle test is restricted to disposable GitHub Actions runners.' }
    $installPath = Join-Path $env:LOCALAPPDATA 'Programs\NexaPage'
    $app = Join-Path $installPath 'NexaPage.exe'
    $uninstaller = Join-Path $installPath 'Uninstall.exe'
    $shortcut = Join-Path ([Environment]::GetFolderPath('Programs')) 'NexaPage.lnk'
    $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\NexaPage'
    if (Test-Path $installPath) { throw 'Test runner unexpectedly has an existing NexaPage installation.' }

    function Invoke-CheckedProcess([string]$File, [string]$Arguments) {
        $p = Start-Process -FilePath $File -ArgumentList $Arguments -PassThru
        if (-not $p.WaitForExit(180000)) { $p.Kill(); throw "Timed out: $File" }
        if ($p.ExitCode -ne 0) { throw "Process failed ($($p.ExitCode)): $File" }
    }

    $env:QT_QPA_PLATFORM = 'offscreen'
    Invoke-CheckedProcess $setup '/S'
    if (-not (Test-Path $app) -or -not (Test-Path $shortcut) -or -not (Test-Path $key)) {
        throw 'Installer did not create the app, Start Menu shortcut and uninstall registration.'
    }
    if ((Get-ItemProperty $key).DisplayVersion -ne $Version) { throw 'Incorrect registered version.' }
    Invoke-CheckedProcess $app '--smoke-test'
    $sentinel = Join-Path $installPath 'user-file-keep.txt'
    Set-Content -LiteralPath $sentinel -Value 'Must not be removed'
    Invoke-CheckedProcess $setup '/S'
    if (-not (Test-Path $sentinel) -or -not (Test-Path $app)) { throw 'Upgrade removed user file or app.' }
    Invoke-CheckedProcess $app '--smoke-test'
    Invoke-CheckedProcess $uninstaller ("/S _?=$installPath")
    if ((Test-Path $app) -or (Test-Path $key) -or (Test-Path $shortcut) -or -not (Test-Path $sentinel)) {
        throw 'Uninstall failed or removed an unrelated file.'
    }
    Remove-Item -LiteralPath $sentinel -Force
    if (Test-Path $uninstaller) { Remove-Item -LiteralPath $uninstaller -Force }
    if (Test-Path $installPath) {
        if (Get-ChildItem -LiteralPath $installPath -Force) { throw "Uninstall left unexpected application files." }
        Remove-Item -LiteralPath $installPath -Force
    }
    Write-Host 'Installed app, upgrade, installed smoke test and safe uninstall passed.'
}
