# SnapTV Studio — Windows Helper Script
# Run in PowerShell (Run as Administrator for the firewall rule).

param(
    [int]$Port = 8765,
    [switch]$CreateShortcut
)

$ErrorActionPreference = "Stop"
$RuleName = "SnapTV Studio (LAN Remote & TV Browser)"

Write-Host "Configuring Windows Firewall for TCP port $Port (Private networks only)..." -ForegroundColor Cyan
$existing = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue
if (-not $existing) {
    New-NetFirewallRule `
        -DisplayName $RuleName `
        -Direction Inbound `
        -Protocol TCP `
        -LocalPort $Port `
        -Profile Private `
        -Action Allow | Out-Null
    Write-Host "Firewall rule added successfully." -ForegroundColor Green
} else {
    Write-Host "Firewall rule already exists." -ForegroundColor Yellow
}

if ($CreateShortcut) {
    $WshShell = New-Object -ComObject WScript.Shell
    $Desktop = [Environment]::GetFolderPath("Desktop")
    $Shortcut = $WshShell.CreateShortcut((Join-Path $Desktop "SnapTV Studio.lnk"))
    $Shortcut.TargetPath = Join-Path $PSScriptRoot "start.bat"
    $Shortcut.WorkingDirectory = $PSScriptRoot
    $Shortcut.Description = "Launch SnapTV Studio for Samsung Smart TV"
    $Shortcut.Save()
    Write-Host "Desktop shortcut created: SnapTV Studio.lnk" -ForegroundColor Green
}

Write-Host "Done! Double-click start.bat to launch SnapTV Studio." -ForegroundColor Cyan
