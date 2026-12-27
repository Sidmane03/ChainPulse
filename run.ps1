param(
    [Parameter(Position = 0)]
    [string]$Command = "help",

    [Parameter(Position = 1, ValueFromRemainingArguments = $true)]
    [string[]]$Rest
)

$ErrorActionPreference = "Stop"
$Py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Py)) {
    Write-Error "Virtual environment not found at $Py. Run: python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
    exit 1
}

switch ($Command) {
    "ui"         { & $Py -m chainpulse dashboard @Rest }
    "mcp"        { & $Py -m chainpulse inventory-refresh --source official reference --max-pages 2 }
    "mcp-full"   { & $Py -m chainpulse inventory-refresh @Rest }
    "mcp-demo"   { & $Py -m chainpulse inventory-refresh --offline }
    "mcp-status" { & $Py -m chainpulse inventory-status @Rest }
    "mcp-show"       { & $Py -m chainpulse inventory-show @Rest }
    "watch"          { & $Py -m chainpulse watchlist-refresh @Rest }
    "watch-demo"     { & $Py -m chainpulse watchlist-refresh --offline }
    "watch-findings" { & $Py -m chainpulse watchlist-findings @Rest }
    "watch-deps"     { & $Py -m chainpulse watchlist-packages @Rest }
    "scan"           { & $Py -m chainpulse scan @Rest }
    default {
        Write-Host ""
        Write-Host "ChainPulse Quick Launcher" -ForegroundColor Cyan
        Write-Host "-------------------------"
        Write-Host "  .\run.ps1 ui                 Open local web dashboard (v1.0 dependency scans)"
        Write-Host "  .\run.ps1 ui --demo          Open dashboard with fictional demo data"
        Write-Host "  .\run.ps1 mcp                Quick live MCP refresh (2 pages) + status"
        Write-Host "  .\run.ps1 mcp-full           Full live MCP refresh (all 5 sources) + status"
        Write-Host "  .\run.ps1 mcp-demo           Offline synthetic MCP inventory + status"
        Write-Host "  .\run.ps1 mcp-status         Show saved MCP inventory status"
        Write-Host "  .\run.ps1 mcp-show <name>    Inspect a project/listing by name or ID"
        Write-Host "  .\run.ps1 watch              Refresh MCP/agent dependency watchlist"
        Write-Host "  .\run.ps1 watch-demo         Offline synthetic dependency watchlist"
        Write-Host "  .\run.ps1 watch-findings     Show ranked advisories for tracked deps"
        Write-Host "  .\run.ps1 watch-deps         List most widely used MCP/agent deps"
        Write-Host "  .\run.ps1 scan <file>        Scan a package-lock.json or requirements.txt"
        Write-Host ""
        return
    }
}

exit $LASTEXITCODE
