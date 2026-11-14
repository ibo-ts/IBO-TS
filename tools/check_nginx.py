import subprocess

out = subprocess.check_output(['powershell', '-NoProfile', '-Command', 'Get-CimInstance Win32_Process | Where-Object { $_.Name -like "*nginx*" } | Select-Object ProcessId, CommandLine | Format-List']).decode()
print("NGINX PROCESSES:\n", out)
