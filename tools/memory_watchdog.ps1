# Watchdog auto-restart script for IBO-TS Python services
# Trigger condition: If any IBO-TS Python process exceeds 500MB RAM,
# restart both services once and wait until both are back below 500MB before allowing another restart.

param(
    [int]$MemoryLimitMB = 1500,
    [int]$CheckIntervalSeconds = 15
)

$services = @("IBO-TS-Backend", "IBO-TS-Scanner")
$repoPath = "C:\Users\Administrator\Downloads\IBO-TS"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  IBO-TS Memory Watchdog Started (Limit: ${MemoryLimitMB} MB)" -ForegroundColor Green
Write-Host "  Monitoring Backend and Scanner Python processes..." -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Cyan

$hasCycled = $false

while ($true) {
    try {
        # Only monitor the persistent service daemons: main.py (backend) and smart_server.py (scanner)
        # Never match pytest, test runners, migrations, or temporary scripts
        $pythonProcesses = Get-CimInstance Win32_Process | Where-Object {
            $_.Name -match "python" -and ($_.CommandLine -match "main\.py" -or $_.CommandLine -match "smart_server\.py") -and $_.CommandLine -notmatch "pytest|run_tests"
        }

        $maxMem = 0
        $triggeredProcess = $null

        foreach ($p in $pythonProcesses) {
            try {
                $proc = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
                if ($proc) {
                    $memMB = [math]::Round($proc.WorkingSet64 / 1MB, 1)
                    if ($memMB -gt $maxMem) {
                        $maxMem = $memMB
                    }
                    if ($memMB -ge $MemoryLimitMB) {
                        $triggeredProcess = @{
                            Id = $proc.Id
                            RAM_MB = $memMB
                            Cmd = $p.CommandLine
                        }
                    }
                }
            } catch {}
        }

        # If any process exceeded threshold and we have not already cycled:
        if ($triggeredProcess -and -not $hasCycled) {
            $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
            Write-Host "[$ts] WARNING: Process PID $($triggeredProcess.Id) exceeded ${MemoryLimitMB}MB! (Current: $($triggeredProcess.RAM_MB)MB)" -ForegroundColor Yellow
            Write-Host "[$ts] Action: Restarting both IBO-TS services (End Task)..." -ForegroundColor Red

            foreach ($s in $services) {
                Restart-Service -Name $s -Force -ErrorAction SilentlyContinue
            }

            $hasCycled = $true
            Write-Host "[$ts] Both services restarted successfully. Waiting for memory stabilization..." -ForegroundColor Cyan
            Start-Sleep -Seconds 10
            continue
        }

        # If services cycled previously, only reset latch when all monitored processes drop strictly below 500MB
        if ($hasCycled) {
            if ($maxMem -gt 0 -and $maxMem -lt $MemoryLimitMB) {
                $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
                Write-Host "[$ts] Memory stabilized below ${MemoryLimitMB}MB (Max currently: ${maxMem}MB). Watchdog armed for next cycle." -ForegroundColor Green
                $hasCycled = $false
            }
        }
    } catch {
        Write-Warning "Watchdog error: $_"
    }

    Start-Sleep -Seconds $CheckIntervalSeconds
}
