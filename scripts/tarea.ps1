param([string]$bat)
$log = Join-Path $PSScriptRoot 'tarea.log'
try {
  $user = "$env:USERDOMAIN\$env:USERNAME"
  $a = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument "/c start /min $bat"
  $t = New-ScheduledTaskTrigger -AtLogOn -User $user
  $t.Delay = 'PT30S'
  $p = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest
  $s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
  Register-ScheduledTask -TaskName 'Control de PC iPad' -Action $a -Trigger $t -Principal $p -Settings $s -Force | Out-Null
  "$(Get-Date) OK: tarea creada para $user -> $bat" | Out-File $log -Encoding utf8
} catch {
  "$(Get-Date) ERROR: $($_.Exception.Message)" | Out-File $log -Encoding utf8
}
