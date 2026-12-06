$ErrorActionPreference = "Stop"
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = (Get-Command python).Source
$TaskName = "YTFactory-AutoPublish"

$Action = New-ScheduledTaskAction -Execute $PythonExe -Argument "pipeline.py --auto" -WorkingDirectory $ProjectDir
# Run 3x/week (Tue, Thu, Sat) at 02:00 WIB -> ready for US Prime Time schedule
$Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Tuesday,Thursday,Saturday -At 2:00AM
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Force
Write-Host "Scheduled task '$TaskName' registered (Tue/Thu/Sat at 02:00 local time)." -ForegroundColor Green
