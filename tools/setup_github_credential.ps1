# Reads the classic PAT from the gitignored temp file and installs it into
# Git's credential helper. The token is never printed.
$patFile = 'C:\Users\Administrator\AppData\Local\Temp\2\opencode\github_pat.txt'

if (-not (Test-Path $patFile)) {
    throw "PAT file not found: $patFile"
}
$lines = [System.IO.File]::ReadAllLines($patFile)
$pat = ($lines | Where-Object { $_.Trim().Length -gt 0 } | Select-Object -First 1)
if (-not $pat) { throw "PAT file is empty" }
$pat = $pat.Trim()

# Username for a classic PAT is your GitHub account username.
$user = 'irancoincfb-star'

$input = "protocol=https`nhost=github.com`nusername=$user`npassword=$pat`n`n"
$input | git credential approve

# Clear the plaintext file immediately after importing.
[System.IO.File]::WriteAllText($patFile, '', (New-Object System.Text.UTF8Encoding($false)))

Write-Output 'GITHUB_CREDENTIAL_IMPORTED (token not displayed; temp file cleared)'
