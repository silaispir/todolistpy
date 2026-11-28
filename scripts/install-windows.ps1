[CmdletBinding(DefaultParameterSetName = 'BuildAndInstall')]
param(
    [Parameter(Mandatory, ParameterSetName = 'InstallExisting')]
    [string] $ExecutablePath,

    [Parameter(Mandatory, ParameterSetName = 'BuildOnly')]
    [switch] $BuildOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'This script requires Windows.'
}

function Invoke-CheckedCommand {
    param([string] $Program, [string[]] $CommandArguments)

    & $Program @CommandArguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Program exited with code $LASTEXITCODE."
    }
}

$appName = 'Pixel Pink'
$exeName = "$appName.exe"
$repoRoot = Split-Path -Parent $PSScriptRoot

if (-not $ExecutablePath) {
    $buildRoot = Join-Path $repoRoot '.desktop-build'
    $venvPath = Join-Path $buildRoot 'venv'
    $buildPython = Join-Path $venvPath 'Scripts/python.exe'
    $requirements = Join-Path $repoRoot 'requirements.txt'
    $assets = Join-Path $repoRoot 'public'
    $entryPoint = Join-Path $repoRoot 'main.py'
    $icon = Join-Path $PSScriptRoot 'pixel-pink.ico'
    $distFolder = Join-Path $buildRoot 'dist'

    if (-not (Test-Path -LiteralPath $buildPython)) {
        Invoke-CheckedCommand python @('-I', '-m', 'venv', $venvPath)
    }
    Invoke-CheckedCommand $buildPython @('-I', '-m', 'pip', 'install', '-r', $requirements, 'PyInstaller==6.22.3')
    Invoke-CheckedCommand $buildPython @(
        '-I', '-m', 'PyInstaller', '--noconfirm', '--noupx', '--onefile', '--windowed',
        '--name', $appName, '--icon', $icon, '--add-data', "${assets}:public",
        '--distpath', $distFolder, '--workpath', (Join-Path $buildRoot 'work'),
        '--specpath', $buildRoot, $entryPoint
    )
    $ExecutablePath = Join-Path $distFolder $exeName
}

$source = Get-Item -LiteralPath $ExecutablePath
if ($source.PSIsContainer -or $source.Extension -ne '.exe') {
    throw 'Select a valid Pixel Pink .exe file.'
}
if ($BuildOnly) {
    Write-Output "Built $($source.FullName)"
    return
}

$desktop = [Environment]::GetFolderPath([Environment+SpecialFolder]::DesktopDirectory)
$appData = [Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData)
if (-not $desktop -or -not $appData) {
    throw 'Windows could not locate the desktop or local application folder.'
}
$installFolder = Join-Path $appData 'Programs/Pixel Pink'
$installedApp = Join-Path $installFolder $exeName
$shortcutPath = Join-Path $desktop "$appName.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcutExists = Test-Path -LiteralPath $shortcutPath
$shortcut = $shell.CreateShortcut($shortcutPath)
if ($shortcutExists -and $shortcut.TargetPath -ne $installedApp) {
    throw "The existing desktop shortcut '$shortcutPath' points to a different application."
}

$installed = Test-Path -LiteralPath $installedApp
$sourceHash = (Get-FileHash -LiteralPath $source.FullName -Algorithm SHA256).Hash
$sameVersion = $installed -and (Get-FileHash -LiteralPath $installedApp -Algorithm SHA256).Hash -eq $sourceHash
if (-not $sameVersion) {
    if ($installed -and (Get-Process -Name $appName -ErrorAction SilentlyContinue |
            Where-Object Path -EQ $installedApp)) {
        throw 'Close Pixel Pink before updating it.'
    }
    [void] [System.IO.Directory]::CreateDirectory($installFolder)
    $pending = Join-Path $installFolder ('.pixel-pink-' + [guid]::NewGuid().ToString('N') + '.tmp')
    try {
        Copy-Item -LiteralPath $source.FullName -Destination $pending
        if ($installed) {
            $backup = "$pending.backup"
            [System.IO.File]::Replace($pending, $installedApp, $backup)
            Remove-Item -LiteralPath $backup
        } else {
            [System.IO.File]::Move($pending, $installedApp)
        }
    } finally {
        if (Test-Path -LiteralPath $pending) { Remove-Item -LiteralPath $pending }
    }
}

if (-not $shortcutExists) {
    $shortcut.TargetPath = $installedApp
    $shortcut.WorkingDirectory = $installFolder
    $shortcut.IconLocation = "$installedApp,0"
    $shortcut.Description = $appName
    $shortcut.Save()
}
Write-Output "Desktop shortcut ready: $shortcutPath"
