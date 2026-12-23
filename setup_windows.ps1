# SnapTV Studio - Windows Helper Script
# Run in PowerShell. Automatically requests Administrator privileges for the firewall rule.

param(
    [int]$Port = 8765,
    [switch]$CreateShortcut
)

$ErrorActionPreference = "Stop"
$RuleName = "SnapTV Studio (LAN Remote & TV Browser)"

$IsAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)

if (-not $IsAdmin) {
    Write-Host "Administrator privileges are required to add the Windows Firewall rule." -ForegroundColor Yellow
    Write-Host "Requesting elevation (click Yes in the UAC prompt)..." -ForegroundColor Cyan
    $ArgsList = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$PSCommandPath`"", "-Port", "$Port")
    if ($CreateShortcut) {
        $ArgsList += "-CreateShortcut"
    }
    try {
        $Proc = Start-Process -FilePath "powershell.exe" -Verb RunAs -ArgumentList $ArgsList -Wait -PassThru
        if ($Proc.ExitCode -ne 0) {
            Write-Host "Elevated setup exited with code $($Proc.ExitCode)." -ForegroundColor Red
            exit $Proc.ExitCode
        }
        Write-Host "Setup completed." -ForegroundColor Green
        exit 0
    } catch {
        Write-Host "Elevation was cancelled or failed: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "Open PowerShell as Administrator and re-run this script." -ForegroundColor Yellow
        exit 1
    }
}

Write-Host "Configuring Windows Firewall for TCP port $Port (Private networks only)..." -ForegroundColor Cyan
try {
    $existing = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue
    if (-not $existing) {
        New-NetFirewallRule `
            -DisplayName $RuleName `
            -Direction Inbound `
            -Protocol TCP `
            -LocalPort $Port `
            -Profile Private `
            -Action Allow `
            -ErrorAction Stop | Out-Null
        Write-Host "Firewall rule added successfully." -ForegroundColor Green
    } else {
        Write-Host "Firewall rule already exists." -ForegroundColor Yellow
    }
} catch {
    Write-Host "Failed to configure Windows Firewall rule: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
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

Write-Host "Done! Double-click start.bat (or the Desktop shortcut) to launch SnapTV Studio." -ForegroundColor Cyan
