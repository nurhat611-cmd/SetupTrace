param([string]$Compiler = 'ISCC.exe', [string]$BuildDirectory = "$PSScriptRoot\build")
$ErrorActionPreference = 'Stop'
$BuildDirectory = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BuildDirectory)
$dist = Join-Path $BuildDirectory 'dist'
$release = Join-Path $BuildDirectory 'release'
Push-Location $PSScriptRoot
try {
    python -m unittest -v
    if ($LASTEXITCODE -ne 0) { throw 'SetupTrace tests failed.' }
    python -m PyInstaller --noconfirm --windowed --onedir --name SetupTrace --distpath $dist --workpath (Join-Path $BuildDirectory 'temp') --specpath (Join-Path $BuildDirectory 'spec') setuptrace.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
    $bundle = Join-Path $dist 'SetupTrace'
    & "$PSScriptRoot\Copy-RuntimeNotices.ps1" -Bundle $bundle
    $smoke = Start-Process -FilePath (Join-Path $bundle 'SetupTrace.exe') -ArgumentList '--smoke-test' -Wait -PassThru -WindowStyle Hidden
    if ($smoke.ExitCode -ne 0) { throw 'Bundled app failed its smoke test.' }
    & $Compiler "/DAppDist=$bundle" "/O$release" SetupTrace.iss
    if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed.' }
} finally {
    Pop-Location
}

