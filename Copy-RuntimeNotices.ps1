param([Parameter(Mandatory)][string]$Bundle)
$ErrorActionPreference = 'Stop'
$licenseDir = Join-Path $Bundle 'ThirdPartyNotices'
New-Item -ItemType Directory -Force -Path $licenseDir | Out-Null
$runtime = python -c 'import sys; print(sys.base_prefix)'
$pythonLicense = Join-Path $runtime 'LICENSE.txt'
Copy-Item -LiteralPath $pythonLicense -Destination (Join-Path $licenseDir 'Python-and-bundled-components.txt')
$bootloaderLicense = python -c 'import importlib.metadata as m; d=m.distribution("PyInstaller"); print(next(d.locate_file(p) for p in d.files if p.name == "COPYING.txt"))'
Copy-Item -LiteralPath $bootloaderLicense -Destination (Join-Path $licenseDir 'PyInstaller-bootloader.txt')
