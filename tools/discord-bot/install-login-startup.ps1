[CmdletBinding()]
param(
    [switch]$Unregister
)

$ErrorActionPreference = 'Stop'
$botDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$launcher = Join-Path $botDirectory 'start-bot.cmd'
$startupDirectory = [Environment]::GetFolderPath(
    [Environment+SpecialFolder]::Startup
)
$shortcutPath = Join-Path $startupDirectory 'GrindOnly Discord Bot.lnk'

if ([string]::IsNullOrWhiteSpace($startupDirectory)) {
    throw 'Could not locate the current user Startup folder.'
}

if ($Unregister) {
    if (Test-Path -LiteralPath $shortcutPath -PathType Leaf) {
        Remove-Item -LiteralPath $shortcutPath
        Write-Output 'Removed the Grind Only bot login shortcut.'
    }
    else {
        Write-Output 'The Grind Only bot login shortcut is not installed.'
    }
    exit 0
}

if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    throw "Bot launcher not found: $launcher"
}

$shell = New-Object -ComObject 'WScript.Shell'
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = Join-Path $env:SystemRoot 'System32\cmd.exe'
$shortcut.Arguments = '/d /c ""' + $launcher + '""'
$shortcut.WorkingDirectory = $botDirectory
$shortcut.WindowStyle = 7
$shortcut.Description = 'Starts the Grind Only Discord bot at user sign-in.'
$shortcut.Save()

Write-Output 'Installed the Grind Only bot login shortcut.'
Write-Output 'The bot will start in your user session when you sign in to Windows.'
