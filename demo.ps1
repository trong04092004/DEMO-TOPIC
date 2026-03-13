param(
    [string]$GatewayBaseUrl = "http://localhost:8000",
    [int]$BookId = 1,
    [int]$RateLimitBurst = 40,
    [switch]$SkipRateLimit,
    [switch]$SkipCircuitBreaker
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

function Write-Section {
    param([string]$Title)
    Write-Host ""
    Write-Host "========== $Title ==========" -ForegroundColor Cyan
}

function Invoke-Get {
    param(
        [string]$Url,
        [hashtable]$Headers = @{},
        [int]$TimeoutSec = 20
    )

    try {
        return Invoke-WebRequest -UseBasicParsing -Uri $Url -Headers $Headers -TimeoutSec $TimeoutSec
    }
    catch {
        if ($_.Exception.Response) {
            return $_.Exception.Response
        }
        throw
    }
}

function Show-Status {
    param([string]$Label, [object]$Response)

    $status = [int]$Response.StatusCode
    Write-Host ("{0,-22}: {1}" -f $Label, $status)
}

Write-Section "API Gateway Demo Script"
Write-Host "Gateway URL             : $GatewayBaseUrl"
Write-Host "Book ID                 : $BookId"
Write-Host "Skip rate limit demo    : $SkipRateLimit"
Write-Host "Skip circuit demo       : $SkipCircuitBreaker"

Write-Section "Health Check"
$fastUrl = "$GatewayBaseUrl/api/book/$BookId/fast/"
$fullUrl = "$GatewayBaseUrl/api/book/$BookId/full/"
$booksUrl = "$GatewayBaseUrl/api/books/"
$antiUrl = "$GatewayBaseUrl/api/gateway/anti-patterns/"
$circuitUrl = "$GatewayBaseUrl/api/gateway/circuit-breakers/"
$cacheResetUrl = "$GatewayBaseUrl/api/gateway/cache/reset/"

$fastResp = Invoke-Get -Url $fastUrl
$fullResp = Invoke-Get -Url $fullUrl
$booksResp = Invoke-Get -Url $booksUrl
$antiResp = Invoke-Get -Url $antiUrl
Show-Status -Label "Fast endpoint" -Response $fastResp
Show-Status -Label "Full endpoint" -Response $fullResp
Show-Status -Label "Books endpoint" -Response $booksResp
Show-Status -Label "Anti-pattern endpoint" -Response $antiResp

Write-Section "Idea 1 - Smart Aggregation"
$fastJson = ($fastResp.Content | ConvertFrom-Json)
$fullJson = ($fullResp.Content | ConvertFrom-Json)
Write-Host "FAST mode fields: book + price + rating"
Write-Host "mode=$($fastJson.mode), degraded=$($fastJson.degraded)"
Write-Host "FULL mode fields: all services"
Write-Host "mode=$($fullJson.mode), degraded=$($fullJson.degraded)"

Write-Section "Idea 4 - Cache"
$cacheResetResp = Invoke-Get -Url $cacheResetUrl
Show-Status -Label "Cache reset endpoint" -Response $cacheResetResp
$booksResp1 = Invoke-Get -Url $booksUrl
$booksResp2 = Invoke-Get -Url $booksUrl
Write-Host "First /api/books/ X-Cache : $($booksResp1.Headers['X-Cache'])"
Write-Host "Second /api/books/ X-Cache: $($booksResp2.Headers['X-Cache'])"

Write-Section "Correlation ID Demo"
$cid = "demo-script-001"
$cidResp = Invoke-Get -Url $fullUrl -Headers @{"X-Correlation-ID"=$cid}
$cidJson = ($cidResp.Content | ConvertFrom-Json)
Write-Host "Request X-Correlation-ID : $cid"
Write-Host "Response header          : $($cidResp.Headers['X-Correlation-ID'])"
Write-Host "Response payload         : $($cidJson.correlation_id)"

if (-not $SkipRateLimit) {
    Write-Section "Idea 3 - Rate Limiting"
    $codes = @()
    1..$RateLimitBurst | ForEach-Object {
        $r = Invoke-Get -Url $booksUrl -TimeoutSec 5
        $codes += [int]$r.StatusCode
    }
    $count429 = ($codes | Where-Object { $_ -eq 429 }).Count
    Write-Host "Total calls: $RateLimitBurst"
    Write-Host "429 count  : $count429"
}
else {
    Write-Section "Idea 3 - Rate Limiting"
    Write-Host "Skipped"
}

if (-not $SkipCircuitBreaker) {
    Write-Section "Idea 2 + Circuit Breaker Demo"
    try {
        docker compose stop review_service | Out-Null
        Start-Sleep -Seconds 2

        1..5 | ForEach-Object {
            $null = Invoke-Get -Url $fullUrl -TimeoutSec 10
        }

        $fullAfterStop = Invoke-Get -Url $fullUrl
        $fullAfterStopJson = ($fullAfterStop.Content | ConvertFrom-Json)
        Write-Host "Full status while review down: $([int]$fullAfterStop.StatusCode)"
        Write-Host "degraded: $($fullAfterStopJson.degraded)"
        Write-Host "review service status: $($fullAfterStopJson.service_status.review)"

        $cbResp = Invoke-Get -Url $circuitUrl
        $cbJson = ($cbResp.Content | ConvertFrom-Json)
        Write-Host "review circuit state : $($cbJson.circuits.review.state)"
        Write-Host "review failure count : $($cbJson.circuits.review.failure_count)"
        Write-Host "open seconds remain  : $($cbJson.circuits.review.remaining_open_seconds)"
    }
    finally {
        docker compose start review_service | Out-Null
    }
}
else {
    Write-Section "Idea 2 + Circuit Breaker Demo"
    Write-Host "Skipped"
}

Write-Section "Idea 10 - Anti-Patterns"
$antiJson = ($antiResp.Content | ConvertFrom-Json)
Write-Host "Title: $($antiJson.title)"
$antiJson.items | ForEach-Object {
    Write-Host ("- {0}" -f $_.problem)
}

Write-Section "Done"
Write-Host "Demo script completed successfully." -ForegroundColor Green
