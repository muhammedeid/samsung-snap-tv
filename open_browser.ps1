param(
    [int]$Port = 8765
)

$Url = "http://127.0.0.1:$Port/"
$StatusUrl = "${Url}api/status"
$Ready = $false

for ($i = 0; $i -lt 40; $i++) {
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $StatusUrl -TimeoutSec 1 | Out-Null
        $Ready = $true
        break
    } catch {
        Start-Sleep -Milliseconds 300
    }
}

if (-not $Ready) {
    exit 0
}

$EdgeCmd = Get-Command msedge -ErrorAction SilentlyContinue
$EdgePath = Join-Path ${env:ProgramFiles(x86)} "Microsoft\Edge\Application\msedge.exe"
$ChromePath = Join-Path $env:ProgramFiles "Google\Chrome\Application\chrome.exe"

if ($EdgeCmd) {
    Start-Process msedge -ArgumentList "--app=$Url"
} elseif (Test-Path $EdgePath) {
    Start-Process $EdgePath -ArgumentList "--app=$Url"
} elseif (Test-Path $ChromePath) {
    Start-Process $ChromePath -ArgumentList "--app=$Url"
} else {
    Start-Process $Url
}
