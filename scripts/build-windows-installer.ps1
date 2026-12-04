param(
    [Parameter(Mandatory = $true)][string]$Archive,
    [string]$OutputDirectory = "target/desktop-candidates"
)
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path $PSScriptRoot -Parent
$archivePath = (Resolve-Path $Archive).Path
python (Join-Path $PSScriptRoot "verify-desktop-package.py") (Split-Path $archivePath -Parent)
if ($LASTEXITCODE -ne 0) { throw "Package verification failed" }
$makensis = Get-Command makensis -ErrorAction SilentlyContinue
if (-not $makensis) {
    $candidate = Join-Path ${env:ProgramFiles(x86)} "NSIS/makensis.exe"
    if (-not (Test-Path $candidate)) { throw "Install NSIS before building the Windows installer" }
    $compiler = $candidate
} else { $compiler = $makensis.Source }
$stage = Join-Path ([System.IO.Path]::GetTempPath()) ("monke-installer-" + [guid]::NewGuid())
try {
    Expand-Archive -LiteralPath $archivePath -DestinationPath $stage
    $folders = @(Get-ChildItem $stage -Directory)
    if ($folders.Count -ne 1) { throw "Expected one verified package folder" }
    $package = $folders[0].FullName
    $info = Get-Content (Join-Path $package "BUILD-INFO.json") -Raw | ConvertFrom-Json
    if ($info.platform -ne "windows" -or $info.architecture -ne "x86_64") { throw "A native Windows x64 package is required" }
    New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
    $output = Join-Path (Resolve-Path $OutputDirectory).Path ("MonkeClient-" + $info.version + "-windows-x86_64-setup.exe")
    Push-Location (Join-Path $repoRoot "distribution/windows")
    try {
        & $compiler "/DINPUT_DIR=$package" "/DOUTPUT_FILE=$output" "/DPRODUCT_VERSION=$($info.version)" "monkeclient.nsi"
        if ($LASTEXITCODE -ne 0) { throw "NSIS compilation failed" }
    } finally { Pop-Location }
    $stream = [System.IO.File]::OpenRead($output)
    try { if ($stream.ReadByte() -ne 77 -or $stream.ReadByte() -ne 90) { throw "Installer is not a Windows executable" } }
    finally { $stream.Dispose() }
    $hash = (Get-FileHash -Algorithm SHA256 $output).Hash.ToLowerInvariant()
    "$hash  $([System.IO.Path]::GetFileName($output))" | Set-Content -Encoding ascii ($output + ".sha256")
    Write-Output $output
} finally {
    if (Test-Path $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
