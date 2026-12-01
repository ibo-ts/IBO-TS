# ==============================================================================
# IBO-TS 24/7 Unattended Keepalive Watchdog (Windows VPS / Service Health)
# Runs under NT AUTHORITY\SYSTEM via Scheduled Task (Boot + every 2 minutes),
# completely independent of user logon, RDP sessions, or Antigravity IDE.
# ==============================================================================
$ErrorActionPreference = "SilentlyContinue"

$RepoRoot   = "C:\Users\Administrator\Downloads\IBO-TS"
$LogDir     = "$RepoRoot\logs"
$WatchLog   = "$LogDir\watchdog.log"
$HeartFile  = "$LogDir\watchdog_heartbeat.json"
$NginxDir   = "C:\Users\Administrator\AppData\Local\Microsoft\WinGet\Packages\nginxinc.nginx_Microsoft.Winget.Source_8wekyb3d8bbwe\nginx-1.31.8"
$NginxExe   = "$NginxDir\nginx.exe"
$NginxCfg   = "$RepoRoot\nginx\nginx-windows.conf"

if (!(Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

# Locate NSSM dynamically (fallback to WinGet link)
$NssmExe = "C:\Users\Administrator\AppData\Local\Microsoft\WinGet\Links\nssm.exe"
if (!(Test-Path $NssmExe)) {
    $cmd = Get-Command nssm.exe -ErrorAction SilentlyContinue
    if ($cmd) { $NssmExe = $cmd.Source }
}

function Write-WatchLog {
    param([string]$Level, [string]$Message)
    $ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    Add-Content -Path $WatchLog -Value "$ts [$Level] $Message" -Encoding UTF8
    # Rotate watchdog.log cleanly if it exceeds 2 MB
    if (Test-Path $WatchLog) {
        $item = Get-Item $WatchLog -ErrorAction SilentlyContinue
        if ($item -and $item.Length -gt 2097152) {
            $tail = Get-Content $WatchLog -Tail 500 -Encoding UTF8
            Set-Content -Path $WatchLog -Value $tail -Encoding UTF8
        }
    }
}

function Test-HttpHealth {
    param([string]$Url, [int]$TimeoutSec = 8)
    try {
        # Loopback Guard: Bypass all system/VPN proxies so 127.0.0.1 checks never fail
        $req = [System.Net.HttpWebRequest]::Create($Url)
        $req.Proxy = [System.Net.GlobalProxySelection]::GetEmptyWebProxy()
        $req.Timeout = $TimeoutSec * 1000
        $req.ReadWriteTimeout = $TimeoutSec * 1000
        $resp = [System.Net.HttpWebResponse]$req.GetResponse()
        $code = [int]$resp.StatusCode
        $resp.Close()
        return ($code -ge 200 -and $code -lt 500)
    } catch [System.Net.WebException] {
        if ($_.Response) {
            $code = [int]$_.Response.StatusCode
            $_.Response.Close()
            # Any HTTP response 200..499 proves the process is actively listening
            return ($code -ge 200 -and $code -lt 500)
        }
        return $false
    } catch {
        return $false
    }
}

function Restart-IboService {
    param([string]$ServiceName, [string]$Reason)
    Write-WatchLog -Level "WARN" -Message "Restarting $ServiceName ($Reason)..."
    if (Test-Path $NssmExe) {
        & $NssmExe restart $ServiceName | Out-Null
    } else {
        Restart-Service -Name $ServiceName -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 3
    $s = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
    if ($s -and $s.Status -eq "Running") {
        Write-WatchLog -Level "INFO" -Message "$ServiceName recovered (Status=Running)."
    } else {
        Write-WatchLog -Level "ERROR" -Message "$ServiceName status after restart: $($s.Status)"
    }
}

$actions = @()

# 0. Prevent IIS w3svc from ever stealing port 80
$w3 = Get-Service -Name "w3svc" -ErrorAction SilentlyContinue
if ($w3 -and $w3.Status -ne "Stopped") {
    Stop-Service -Name "w3svc" -Force -ErrorAction SilentlyContinue
    Set-Service -Name "w3svc" -StartupType Disabled -ErrorAction SilentlyContinue
    Write-WatchLog -Level "WARN" -Message "Stopped and disabled conflicting IIS w3svc."
    $actions += "stopped_w3svc"
}

# 0b. Cloudflare Direct Route Guard (Guarantees zero-packet-loss tunnel bypassing VPN)
$testRoute = Find-NetRoute -RemoteIPAddress "198.41.200.73" -ErrorAction SilentlyContinue
if ($testRoute -and $testRoute.InterfaceAlias -ne "Ethernet") {
    $cfSubnets = @(
        "198.41.0.0 mask 255.255.0.0",
        "173.245.48.0 mask 255.255.240.0",
        "104.16.0.0 mask 255.240.0.0",
        "172.64.0.0 mask 255.248.0.0",
        "162.158.0.0 mask 255.254.0.0"
    )
    foreach ($subnet in $cfSubnets) {
        cmd.exe /c "route -p add $subnet 107.181.112.1 metric 1 if 9" 2>&1 | Out-Null
    }
    Write-WatchLog -Level "WARN" -Message "Restored Cloudflare direct fiber routing via 107.181.112.1."
    $actions += "restored_cf_routes"
}

# 1. Ensure the core runtime services are running.
$coreServices = @(
    "IBO-TS-Backend",
    "IBO-TS-Scanner",
    "IBO-TS-Nginx",
    "IBO-TS-Cloudflared"
)

foreach ($svcName in $coreServices) {
    $svc = Get-Service -Name $svcName -ErrorAction SilentlyContinue
    if (!$svc) {
        Write-WatchLog -Level "ERROR" -Message "Service $svcName not found!"
        continue
    }
    if ($svc.StartType -ne "Automatic") {
        Set-Service -Name $svcName -StartupType Automatic -ErrorAction SilentlyContinue
        Write-WatchLog -Level "INFO" -Message "Restored StartupType=Automatic for $svcName."
    }
    if ($svc.Status -ne "Running") {
        Write-WatchLog -Level "WARN" -Message "Service $svcName was $($svc.Status); starting..."
        if (Test-Path $NssmExe) {
            & $NssmExe start $svcName | Out-Null
        } else {
            Start-Service -Name $svcName -ErrorAction SilentlyContinue
        }
        Start-Sleep -Seconds 3
        $actions += "started:$svcName"
    }
}

# 2. Verify Cloudflared child process is alive
$cfdProc = Get-Process -Name "cloudflared" -ErrorAction SilentlyContinue
if (!$cfdProc) {
    Restart-IboService -ServiceName "IBO-TS-Cloudflared" -Reason "cloudflared.exe process missing"
    $actions += "restarted:IBO-TS-Cloudflared"
}

# 3. Deep HTTP Keepalive Probe: Backend (:3001)
$backendOk = Test-HttpHealth -Url "http://127.0.0.1:3001/api/v1/ai/engine-health" -TimeoutSec 8
if (!$backendOk) {
    Start-Sleep -Seconds 6
    $backendOk = Test-HttpHealth -Url "http://127.0.0.1:3001/api/v1/ai/engine-health" -TimeoutSec 8
    if (!$backendOk) {
        Restart-IboService -ServiceName "IBO-TS-Backend" -Reason "HTTP /api/v1/ai/engine-health failed twice"
        $actions += "restarted:IBO-TS-Backend"
        Start-Sleep -Seconds 4
        $backendOk = Test-HttpHealth -Url "http://127.0.0.1:3001/" -TimeoutSec 8
    }
}

# 4. Deep HTTP Keepalive Probe: Scanner (:5500)
$scannerOk = Test-HttpHealth -Url "http://127.0.0.1:5500/api/status" -TimeoutSec 8
if (!$scannerOk) {
    Start-Sleep -Seconds 6
    $scannerOk = Test-HttpHealth -Url "http://127.0.0.1:5500/api/status" -TimeoutSec 8
    if (!$scannerOk) {
        Restart-IboService -ServiceName "IBO-TS-Scanner" -Reason "HTTP /api/status failed twice"
        $actions += "restarted:IBO-TS-Scanner"
        Start-Sleep -Seconds 3
        $scannerOk = Test-HttpHealth -Url "http://127.0.0.1:5500/api/status" -TimeoutSec 8
    }
}

# 5. Deep HTTP Keepalive Probe: Nginx (:80) (only restart if Backend is healthy)
$nginxOk = Test-HttpHealth -Url "http://127.0.0.1:80/api/v1/ai/engine-health" -TimeoutSec 8
if (!$nginxOk -and $backendOk) {
    Start-Sleep -Seconds 5
    $nginxOk = Test-HttpHealth -Url "http://127.0.0.1:80/api/v1/ai/engine-health" -TimeoutSec 8
    if (!$nginxOk) {
        if ((Test-Path $NginxExe) -and (Test-Path $NginxCfg)) {
            & $NginxExe -p $NginxDir -t -c $NginxCfg 2>&1 | Out-Null
            if ($LASTEXITCODE -eq 0) {
                Restart-IboService -ServiceName "IBO-TS-Nginx" -Reason "HTTP :80 probe failed twice with valid config"
                $actions += "restarted:IBO-TS-Nginx"
                Start-Sleep -Seconds 2
                $nginxOk = Test-HttpHealth -Url "http://127.0.0.1:80/api/v1/ai/engine-health" -TimeoutSec 8
            } else {
                Write-WatchLog -Level "ERROR" -Message "Nginx probe failed and nginx -t reported syntax error; skipping restart."
            }
        }
    }
}

# 5b. Deep HTTP Keepalive Probe: Hermes Dashboard (:9119)
# Cooldown guard: the previous version relaunched the dashboard every 2 minutes
# forever when the dashboard was intentionally stopped, flooding watchdog.log
# and spawning duplicate processes. Attempt at most once per cooldown window.
$hermesBin = "C:\Users\Administrator\AppData\Local\hermes\bin\hermes.exe"
$hermesStateFile = "C:\Users\Administrator\Downloads\IBO-TS\scanner_data\hermes_watchdog_state.json"
$hermesCooldownMinutes = 30
$hermesOk = Test-HttpHealth -Url "http://127.0.0.1:9119/" -TimeoutSec 6

$hermesInCooldown = $false
if (Test-Path $hermesStateFile) {
    try {
        $hermesState = Get-Content $hermesStateFile -Raw | ConvertFrom-Json
        if ($hermesState.last_attempt_utc) {
            $lastAttempt = [datetime]::Parse($hermesState.last_attempt_utc)
            if (((Get-Date) - $lastAttempt).TotalMinutes -lt $hermesCooldownMinutes) {
                $hermesInCooldown = $true
            }
        }
    } catch {
        $hermesInCooldown = $false
    }
}

if (!$hermesOk -and (Test-Path $hermesBin) -and !$hermesInCooldown) {
    Start-Sleep -Seconds 3
    $hermesOk = Test-HttpHealth -Url "http://127.0.0.1:9119/" -TimeoutSec 6
    if (!$hermesOk) {
        Write-WatchLog -Level "WARN" -Message "Hermes Dashboard (:9119) unresponsive; launching daemon (cooldown $hermesCooldownMinutes min)..."
        Start-Process -FilePath $hermesBin -ArgumentList "dashboard --port 9119 --skip-build --no-open" -WindowStyle Hidden
        Start-Sleep -Seconds 4
        $hermesOk = Test-HttpHealth -Url "http://127.0.0.1:9119/" -TimeoutSec 6
        if ($hermesOk) {
            Write-WatchLog -Level "INFO" -Message "Hermes Dashboard recovered on port 9119."
            $actions += "started:hermes_dashboard"
        }
        @{ last_attempt_utc = (Get-Date).ToUniversalTime().ToString("o") } |
            ConvertTo-Json -Compress | Set-Content -Path $hermesStateFile -Encoding UTF8
    }
} elseif (!$hermesOk -and $hermesInCooldown) {
    Write-WatchLog -Level "DEBUG" -Message "Hermes Dashboard (:9119) down; in cooldown - no relaunch this cycle."
}

# 6. Write compact heartbeat JSON (single-file overwrite, zero disk growth)
$serviceStates = @{}
foreach ($svcName in $coreServices) {
    $s = Get-Service -Name $svcName -ErrorAction SilentlyContinue
    $serviceStates[$svcName] = if ($s) { "$($s.Status)" } else { "Missing" }
}

$heartbeat = [ordered]@{
    timestamp_utc          = (Get-Date).ToUniversalTime().ToString("o")
    timestamp_local        = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    backend_http           = $backendOk
    scanner_http           = $scannerOk
    nginx_http             = $nginxOk
    hermes_dashboard_http  = $hermesOk
    cloudflared_up         = [bool](Get-Process -Name "cloudflared" -ErrorAction SilentlyContinue)
    services               = $serviceStates
    actions_taken          = $actions
}

$heartbeat | ConvertTo-Json -Depth 4 | Set-Content -Path $HeartFile -Encoding UTF8
exit 0

