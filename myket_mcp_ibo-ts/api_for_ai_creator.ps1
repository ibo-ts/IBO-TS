<#
.SYNOPSIS
    Generates a secure API Key for AI Orchestrators and destroys previous credentials.
.DESCRIPTION
    Runs python api_for_ai_creator.py inside myket_mcp_ibo-ts.
#>

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$PythonExe = "python"

if (-not (Get-Command $PythonExe -ErrorAction SilentlyContinue)) {
    Write-Error "Python is not installed or not in system PATH."
    exit 1
}

& $PythonExe "$ScriptDir\api_for_ai_creator.py"

