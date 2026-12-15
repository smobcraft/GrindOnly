[CmdletBinding()]
param(
    [switch]$Unregister
)

$ErrorActionPreference = 'Stop'
$taskName = 'GrindOnly Discord Bot'
$botDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$launcher = Join-Path $botDirectory 'start-bot.cmd'
$currentIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
$currentPrincipal = New-Object Security.Principal.WindowsPrincipal($currentIdentity)
if (-not $currentPrincipal.IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)) {
    throw 'Run this script from an elevated PowerShell window.'
}

if ($Unregister) {
    $existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if ($null -eq $existingTask) {
        Write-Output "Scheduled task '$taskName' is not registered."
        exit 0
    }

    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    Write-Output "Removed scheduled task '$taskName'."
    exit 0
}

if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    throw "Bot launcher not found: $launcher"
}

$identity = $currentIdentity.Name
$credential = Get-Credential -UserName $identity -Message (
    'Enter your Windows account password. Windows Task Scheduler stores it securely ' +
    'so the bot can start before sign-in; the password is not written to a file.'
)
if ($null -eq $credential) {
    throw 'Startup task registration was cancelled.'
}
if ($credential.UserName -ne $identity) {
    throw "Use the current Windows account '$identity' for this task."
}

$service = New-Object -ComObject 'Schedule.Service'
$service.Connect()
$rootFolder = $service.GetFolder('\')
$definition = $service.NewTask(0)
$definition.RegistrationInfo.Description = (
    'Starts the Grind Only Discord bot at system startup using the existing local virtual environment.'
)
$definition.Principal.UserId = $identity
$definition.Principal.LogonType = 1
$definition.Principal.RunLevel = 0

$trigger = $definition.Triggers.Create(8)
$trigger.Enabled = $true
$trigger.Delay = 'PT45S'

$action = $definition.Actions.Create(0)
$action.Path = Join-Path $env:SystemRoot 'System32\cmd.exe'
$action.Arguments = '/d /c ""' + $launcher + '""'
$action.WorkingDirectory = $botDirectory

$definition.Settings.StartWhenAvailable = $true
$definition.Settings.DisallowStartIfOnBatteries = $false
$definition.Settings.StopIfGoingOnBatteries = $false
$definition.Settings.MultipleInstances = 2
$definition.Settings.ExecutionTimeLimit = 'PT0S'
$definition.Settings.RestartCount = 3
$definition.Settings.RestartInterval = 'PT1M'

$passwordPointer = [IntPtr]::Zero
$taskPassword = $null
try {
    $passwordPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR(
        $credential.Password
    )
    $taskPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR(
        $passwordPointer
    )
    $rootFolder.RegisterTaskDefinition(
        $taskName,
        $definition,
        6,
        $identity,
        $taskPassword,
        1,
        $null
    ) | Out-Null
}
finally {
    $taskPassword = $null
    if ($passwordPointer -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordPointer)
    }
}

Write-Output "Registered '$taskName' to start 45 seconds after system startup."
Write-Output 'The task runs as your Windows account with least privilege.'
