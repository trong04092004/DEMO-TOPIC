# Bookstore Microservices + API Gateway Demo

## 1) Overview
This repository is a microservices-based bookstore system running on Docker.
The API Gateway is used as a single entry point to aggregate data from multiple services.

Core services:
- `book_service`
- `inventory_service`
- `pricing_service`
- `rating_service`
- `review_service`
- `recommendation_service`
- `user_service`
- `api_gateway`
- `client`

## 2) What Is Implemented For The Presentation
The following ideas are implemented directly in the API Gateway:

### Idea 1: Smart Aggregation Modes (Fast vs Full)
- `GET /api/book/<id>/fast/`
  - Book + Pricing + Rating
  - Lower latency, smaller payload
- `GET /api/book/<id>/full/`
  - Full aggregation from all downstream services
- `GET /api/book/<id>/`
  - Compatible full mode endpoint

Presentation angle:
- Show how gateway can shape payloads based on client needs.

### Idea 2: Graceful Fallback / Degraded Response
- In full mode, non-critical services fallback to default values when unavailable.
- Response includes:
  - `degraded: true/false`
  - `service_status` map per downstream service

Presentation angle:
- Stop one downstream service and show gateway still returns partial response instead of full failure.

### Idea 3: Rate Limiting
- Implemented at gateway level (per IP or `X-API-Key`).
- Exceeding threshold returns `429`.
- Rate limit headers:
  - `X-RateLimit-Limit`
  - `X-RateLimit-Remaining`
  - `X-RateLimit-Window-Seconds`

Presentation angle:
- Show backend protection and abuse control in one place.

### Idea 4: Gateway Cache
- `GET /api/books/` is cached.
- Cache status header:
  - `X-Cache: HIT | MISS | STALE`
- `GET /api/book/<id>/fast/` also has short TTL cache.

Presentation angle:
- Show reduced load on downstream service and faster repeated calls.

### Idea 10: API Gateway Anti-Patterns
- `GET /api/gateway/anti-patterns/`
- Returns anti-pattern list and mitigation:
  - Gateway as mega-service
  - Single point of failure
  - No rate limiting
  - No fallback strategy
  - Unbounded cache TTL

Presentation angle:
- Strong architecture maturity section in your conclusion.

### New Demo: Circuit Breaker
- Gateway tracks failures per downstream service.
- When a service fails consecutively above threshold, circuit opens.
- While open, gateway fails fast (no repeated downstream call) and uses fallback where possible.
- Endpoint to inspect breaker states:
  - `GET /api/gateway/circuit-breakers/`

Presentation angle:
- Show resilience behavior and reduced blast radius during dependency instability.

### New Demo: Correlation ID End-to-End
- Gateway accepts incoming `X-Correlation-ID` or generates one automatically.
- Gateway forwards the same correlation ID to downstream requests.
- Gateway returns `X-Correlation-ID` in response headers and payload in key API responses.

Presentation angle:
- Show request traceability for debugging and observability.

## 3) Quick Start
Run system:

```powershell
docker compose up -d --build
```

Check status:

```powershell
docker compose ps
```

Main URLs:
- Client UI: `http://localhost:3000/`
- Gateway dashboard: `http://localhost:8000/`

Run all demos automatically:

```powershell
.\demo.ps1
```

Optional flags:

```powershell
.\demo.ps1 -SkipRateLimit
.\demo.ps1 -SkipCircuitBreaker
```

## 4) Demo Endpoints
- `http://localhost:8000/api/book/1/fast/`
- `http://localhost:8000/api/book/1/full/`
- `http://localhost:8000/api/book/1/`
- `http://localhost:8000/api/books/`
- `http://localhost:8000/api/gateway/anti-patterns/`
- `http://localhost:8000/api/gateway/circuit-breakers/`

## 5) Suggested Live Demo Script (7-10 minutes)
1. Open `fast` endpoint and explain low-latency payload shaping.
2. Open `full` endpoint and show complete aggregated response.
3. Stop one service (example `review_service`) and call `full` again.
4. Show `degraded=true` and fallback data still returned.
5. Call `/api/books/` repeatedly and show `X-Cache` changes from `MISS` to `HIT`.
6. Send many requests to show `429` with rate-limit headers.
7. Open `/api/gateway/anti-patterns/` and conclude architecture risks + mitigations.
8. Run Circuit Breaker demo and show breaker state transition in `/api/gateway/circuit-breakers/`.
9. Run Correlation ID demo and show same ID in request and response headers.

## 6) Demo Commands
### 6.1 Simulate downstream failure (Idea 2)
```powershell
docker compose stop review_service
Invoke-WebRequest -UseBasicParsing http://localhost:8000/api/book/1/full/
docker compose start review_service
```

### 6.2 Cache demonstration (Idea 4)
```powershell
Invoke-WebRequest -UseBasicParsing http://localhost:8000/api/books/ | Select-Object -ExpandProperty Headers
Invoke-WebRequest -UseBasicParsing http://localhost:8000/api/books/ | Select-Object -ExpandProperty Headers
```
Look for `X-Cache` values.

### 6.3 Rate limiting demonstration (Idea 3)
```powershell
1..40 | ForEach-Object {
  try {
    (Invoke-WebRequest -UseBasicParsing http://localhost:8000/api/books/ -TimeoutSec 5).StatusCode
  }
  catch {
    if ($_.Exception.Response) {
      [int]$_.Exception.Response.StatusCode
    }
  }
}
```
Expected: after threshold, responses include `429`.

### 6.4 Circuit Breaker demonstration
Stop one dependency and trigger repeated failures:

```powershell
docker compose stop review_service

1..5 | ForEach-Object {
  Invoke-WebRequest -UseBasicParsing http://localhost:8000/api/book/1/full/ -TimeoutSec 10 | Out-Null
}

Invoke-WebRequest -UseBasicParsing http://localhost:8000/api/gateway/circuit-breakers/ -TimeoutSec 10

docker compose start review_service
```

Expected:
- Circuit for `review` moves to `OPEN` after threshold failures.
- Full response shows `degraded=true` while review service is down.

### 6.5 Correlation ID demonstration
Send custom correlation ID and verify response header:

```powershell
$headers = @{ "X-Correlation-ID" = "demo-talk-001" }
$resp = Invoke-WebRequest -UseBasicParsing http://localhost:8000/api/book/1/full/ -Headers $headers -TimeoutSec 10
$resp.Headers["X-Correlation-ID"]
$resp.Content
```

Expected:
- Response header `X-Correlation-ID` equals `demo-talk-001`.
- JSON payload includes `correlation_id` with same value.

## 7) Where Gateway Logic Lives
- `api_gateway/gateway/views.py`
- `api_gateway/api_gateway/urls.py`
- `api_gateway/api_gateway/settings.py`
- `api_gateway/gateway/templates/gateway/dashboard.html`

## 8) Notes
- Current cache backend is local memory (`LocMemCache`) for demo simplicity.
- In production, use distributed cache (Redis) and multi-instance gateway.
- Gateway rate limit and cache TTL can be tuned via environment variables in code.

## 9) Circuit Breaker And Correlation ID Config
Gateway environment variables:
- `GATEWAY_CIRCUIT_BREAKER_FAILURE_THRESHOLD` (default: `3`)
- `GATEWAY_CIRCUIT_BREAKER_OPEN_SECONDS` (default: `20`)
- `GATEWAY_REQUEST_TIMEOUT` (default: `2`)

Useful headers for demo:
- `X-Correlation-ID`
- `X-RateLimit-Limit`
- `X-RateLimit-Remaining`
- `X-RateLimit-Window-Seconds`
- `X-Cache`
