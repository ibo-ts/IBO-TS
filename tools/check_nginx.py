import subprocess

def check_nginx():
    out = subprocess.check_output([
        'powershell', '-NoProfile', '-Command',
        'Get-CimInstance Win32_Process | Where-Object { $_.Name -like "*nginx*" } | Select-Object ProcessId, CommandLine | Format-List'
    ]).decode()
    print("NGINX PROCESSES:\n", out)
    return out

if __name__ == "__main__":
    check_nginx()
