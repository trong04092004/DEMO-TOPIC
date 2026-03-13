import os
import threading
import time
import uuid
import requests
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET


BOOK_SERVICE = os.getenv("BOOK_SERVICE_URL", "http://book-service:8000")
INVENTORY_SERVICE = os.getenv("INVENTORY_SERVICE_URL", "http://inventory-service:8000")
RECOMMEND_SERVICE = os.getenv("RECOMMEND_SERVICE_URL", "http://recommendation-service:8000")
REVIEW_SERVICE = os.getenv("REVIEW_SERVICE_URL", "http://review-service:8000")
PRICING_SERVICE = os.getenv("PRICING_SERVICE_URL", "http://pricing-service:8000")
RATING_SERVICE = os.getenv("RATING_SERVICE_URL", "http://rating-service:8000")

REQUEST_TIMEOUT = int(os.getenv("GATEWAY_REQUEST_TIMEOUT", "2"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("GATEWAY_RATE_LIMIT_WINDOW_SECONDS", "60"))
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("GATEWAY_RATE_LIMIT_MAX_REQUESTS", "30"))
BOOK_LIST_CACHE_TTL = int(os.getenv("GATEWAY_BOOK_LIST_CACHE_TTL", "30"))
BOOK_FAST_CACHE_TTL = int(os.getenv("GATEWAY_BOOK_FAST_CACHE_TTL", "20"))

CIRCUIT_BREAKER_FAILURE_THRESHOLD = int(
    os.getenv("GATEWAY_CIRCUIT_BREAKER_FAILURE_THRESHOLD", "3")
)
CIRCUIT_BREAKER_OPEN_SECONDS = int(
    os.getenv("GATEWAY_CIRCUIT_BREAKER_OPEN_SECONDS", "20")
)

_SERVICE_CIRCUITS = {
    "book": {"state": "CLOSED", "failure_count": 0, "opened_until": 0.0, "last_error": ""},
    "inventory": {"state": "CLOSED", "failure_count": 0, "opened_until": 0.0, "last_error": ""},
    "review": {"state": "CLOSED", "failure_count": 0, "opened_until": 0.0, "last_error": ""},
    "pricing": {"state": "CLOSED", "failure_count": 0, "opened_until": 0.0, "last_error": ""},
    "rating": {"state": "CLOSED", "failure_count": 0, "opened_until": 0.0, "last_error": ""},
    "recommendation": {"state": "CLOSED", "failure_count": 0, "opened_until": 0.0, "last_error": ""},
}
_CIRCUIT_LOCK = threading.Lock()


def _correlation_id(request):
    incoming = request.headers.get("X-Correlation-ID")
    if incoming:
        return incoming
    return str(uuid.uuid4())


def _circuit_is_open(service_key):
    now = time.time()
    with _CIRCUIT_LOCK:
        circuit = _SERVICE_CIRCUITS[service_key]
        if circuit["state"] == "OPEN":
            if now < circuit["opened_until"]:
                return True
            # Cooldown is over: close and allow retry.
            circuit["state"] = "CLOSED"
            circuit["failure_count"] = 0
            circuit["opened_until"] = 0.0
        return False


def _circuit_on_success(service_key):
    with _CIRCUIT_LOCK:
        circuit = _SERVICE_CIRCUITS[service_key]
        circuit["state"] = "CLOSED"
        circuit["failure_count"] = 0
        circuit["opened_until"] = 0.0
        circuit["last_error"] = ""


def _circuit_on_failure(service_key, error_text):
    with _CIRCUIT_LOCK:
        circuit = _SERVICE_CIRCUITS[service_key]
        circuit["failure_count"] += 1
        circuit["last_error"] = error_text
        if circuit["failure_count"] >= CIRCUIT_BREAKER_FAILURE_THRESHOLD:
            circuit["state"] = "OPEN"
            circuit["opened_until"] = time.time() + CIRCUIT_BREAKER_OPEN_SECONDS


def _circuit_snapshot():
    now = time.time()
    with _CIRCUIT_LOCK:
        data = {}
        for service_key, circuit in _SERVICE_CIRCUITS.items():
            remaining_open_seconds = max(int(circuit["opened_until"] - now), 0)
            data[service_key] = {
                "state": circuit["state"],
                "failure_count": circuit["failure_count"],
                "remaining_open_seconds": remaining_open_seconds,
                "last_error": circuit["last_error"],
            }
        return data


def _client_id(request):
    api_key = request.headers.get("X-API-Key")
    if api_key:
        return f"apikey:{api_key}"
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        ip = forwarded_for.split(",", 1)[0].strip()
        return f"ip:{ip}"
    return f"ip:{request.META.get('REMOTE_ADDR', 'unknown')}"


def _rate_limit(request, scope):
    key = f"gateway:rl:{scope}:{_client_id(request)}"
    current_count = 1

    if not cache.add(key, current_count, timeout=RATE_LIMIT_WINDOW_SECONDS):
        try:
            current_count = cache.incr(key)
        except ValueError:
            cache.set(key, current_count, timeout=RATE_LIMIT_WINDOW_SECONDS)

    remaining = max(RATE_LIMIT_MAX_REQUESTS - current_count, 0)
    headers = {
        "X-RateLimit-Limit": str(RATE_LIMIT_MAX_REQUESTS),
        "X-RateLimit-Remaining": str(remaining),
        "X-RateLimit-Window-Seconds": str(RATE_LIMIT_WINDOW_SECONDS),
    }

    if current_count > RATE_LIMIT_MAX_REQUESTS:
        resp = JsonResponse(
            {
                "error": "Rate limit exceeded",
                "message": "Too many requests. Please retry later.",
            },
            status=429,
        )
        for key_name, value in headers.items():
            resp[key_name] = value
        return resp
    return headers


def _response_with_headers(data, status=200, headers=None, safe=True):
    response = JsonResponse(data, status=status, safe=safe)
    if headers:
        for key_name, value in headers.items():
            response[key_name] = value
    return response


def _fetch_json(service_key, url, fallback, correlation_id, required=False):
    if _circuit_is_open(service_key):
        error = "circuit_open"
        if required:
            return None, False, error
        return fallback, False, error

    try:
        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            headers={"X-Correlation-ID": correlation_id},
        )
        response.raise_for_status()
        _circuit_on_success(service_key)
        return response.json(), True, None
    except Exception as ex:
        _circuit_on_failure(service_key, str(ex))
        if required:
            return None, False, str(ex)
        return fallback, False, str(ex)


def check_service(url):
    try:
        requests.get(url, timeout=REQUEST_TIMEOUT)
        return "Running"
    except Exception:
        return "Down"


@require_GET
def dashboard(request):
    services = {
        "Book Service": BOOK_SERVICE,
        "Inventory Service": INVENTORY_SERVICE,
        "Recommendation Service": RECOMMEND_SERVICE,
        "Review Service": REVIEW_SERVICE,
        "Pricing Service": PRICING_SERVICE,
        "Rating Service": RATING_SERVICE,
    }

    service_status = []
    for name, url in services.items():
        service_status.append(
            {
                "name": name,
                "url": url,
                "status": check_service(url),
            }
        )

    return render(request, "gateway/dashboard.html", {"services": service_status})


def _book_aggregate_full(book_id, correlation_id):
    book, ok_book, err_book = _fetch_json(
        "book",
        f"{BOOK_SERVICE}/api/books/{book_id}",
        fallback=None,
        correlation_id=correlation_id,
        required=True,
    )
    if not ok_book:
        return {"error": "Book service unavailable", "details": err_book}, 503

    inventory, ok_inventory, _ = _fetch_json(
        "inventory",
        f"{INVENTORY_SERVICE}/api/inventory/{book_id}",
        fallback={"book_id": book_id, "stock": None},
        correlation_id=correlation_id,
    )
    reviews, ok_review, _ = _fetch_json(
        "review",
        f"{REVIEW_SERVICE}/api/reviews/{book_id}",
        fallback=[],
        correlation_id=correlation_id,
    )
    price, ok_price, _ = _fetch_json(
        "pricing",
        f"{PRICING_SERVICE}/api/prices/{book_id}",
        fallback={"book_id": book_id, "price": None, "discount": 0, "final_price": None},
        correlation_id=correlation_id,
    )
    rating, ok_rating, _ = _fetch_json(
        "rating",
        f"{RATING_SERVICE}/api/ratings/{book_id}",
        fallback={"book_id": book_id, "average_rating": None, "total_reviews": 0},
        correlation_id=correlation_id,
    )
    recommend, ok_recommend, _ = _fetch_json(
        "recommendation",
        f"{RECOMMEND_SERVICE}/api/recommend/{book_id}",
        fallback=[],
        correlation_id=correlation_id,
    )

    service_status = {
        "book": ok_book,
        "inventory": ok_inventory,
        "review": ok_review,
        "pricing": ok_price,
        "rating": ok_rating,
        "recommendation": ok_recommend,
    }

    payload = {
        "mode": "full",
        "correlation_id": correlation_id,
        "book": book,
        "inventory": inventory,
        "reviews": reviews,
        "price": price,
        "rating": rating,
        "recommendations": recommend,
        "degraded": not all(service_status.values()),
        "service_status": service_status,
        "circuit_breakers": _circuit_snapshot(),
    }
    return payload, 200


def _book_aggregate_fast(book_id, correlation_id):
    cache_key = f"gateway:book:fast:{book_id}:{correlation_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached, 200, "HIT"

    book, ok_book, err_book = _fetch_json(
        "book",
        f"{BOOK_SERVICE}/api/books/{book_id}",
        fallback=None,
        correlation_id=correlation_id,
        required=True,
    )
    if not ok_book:
        return {"error": "Book service unavailable", "details": err_book}, 503, "MISS"

    price, ok_price, _ = _fetch_json(
        "pricing",
        f"{PRICING_SERVICE}/api/prices/{book_id}",
        fallback={"book_id": book_id, "price": None, "discount": 0, "final_price": None},
        correlation_id=correlation_id,
    )
    rating, ok_rating, _ = _fetch_json(
        "rating",
        f"{RATING_SERVICE}/api/ratings/{book_id}",
        fallback={"book_id": book_id, "average_rating": None, "total_reviews": 0},
        correlation_id=correlation_id,
    )

    payload = {
        "mode": "fast",
        "correlation_id": correlation_id,
        "book": book,
        "price": price,
        "rating": rating,
        "degraded": not (ok_price and ok_rating),
        "service_status": {"book": ok_book, "pricing": ok_price, "rating": ok_rating},
        "circuit_breakers": _circuit_snapshot(),
    }
    cache.set(cache_key, payload, timeout=BOOK_FAST_CACHE_TTL)
    return payload, 200, "MISS"


@require_GET
def book_detail(request, book_id):
    cid = _correlation_id(request)
    rate_limit_result = _rate_limit(request, scope="book_detail")
    if isinstance(rate_limit_result, JsonResponse):
        rate_limit_result["X-Correlation-ID"] = cid
        return rate_limit_result

    payload, status = _book_aggregate_full(book_id, cid)
    rate_limit_result["X-Correlation-ID"] = cid
    return _response_with_headers(payload, status=status, headers=rate_limit_result)


@require_GET
def book_detail_fast(request, book_id):
    cid = _correlation_id(request)
    rate_limit_result = _rate_limit(request, scope="book_detail_fast")
    if isinstance(rate_limit_result, JsonResponse):
        rate_limit_result["X-Correlation-ID"] = cid
        return rate_limit_result

    payload, status, cache_status = _book_aggregate_fast(book_id, cid)
    rate_limit_result["X-Cache"] = cache_status
    rate_limit_result["X-Correlation-ID"] = cid
    return _response_with_headers(payload, status=status, headers=rate_limit_result)


@require_GET
def book_detail_full(request, book_id):
    cid = _correlation_id(request)
    rate_limit_result = _rate_limit(request, scope="book_detail_full")
    if isinstance(rate_limit_result, JsonResponse):
        rate_limit_result["X-Correlation-ID"] = cid
        return rate_limit_result

    payload, status = _book_aggregate_full(book_id, cid)
    rate_limit_result["X-Correlation-ID"] = cid
    return _response_with_headers(payload, status=status, headers=rate_limit_result)


@require_GET
def book_page(request, book_id):
    cid = _correlation_id(request)
    payload, status = _book_aggregate_full(book_id, cid)
    if status != 200:
        response = JsonResponse(payload, status=status)
        response["X-Correlation-ID"] = cid
        return response
    response = render(request, "gateway/book_detail.html", payload)
    response["X-Correlation-ID"] = cid
    return response


@require_GET
def books_list(request):
    cid = _correlation_id(request)
    rate_limit_result = _rate_limit(request, scope="books_list")
    if isinstance(rate_limit_result, JsonResponse):
        rate_limit_result["X-Correlation-ID"] = cid
        return rate_limit_result

    cache_key = "gateway:books:list"
    cached_books = cache.get(cache_key)
    if cached_books is not None:
        rate_limit_result["X-Cache"] = "HIT"
        rate_limit_result["X-Correlation-ID"] = cid
        return _response_with_headers(cached_books, safe=False, headers=rate_limit_result)

    books, ok, error = _fetch_json(
        "book",
        f"{BOOK_SERVICE}/api/books/",
        fallback=[],
        correlation_id=cid,
    )
    if not ok:
        stale_books = cache.get(cache_key)
        if stale_books is not None:
            rate_limit_result["X-Cache"] = "STALE"
            rate_limit_result["X-Correlation-ID"] = cid
            return _response_with_headers(stale_books, safe=False, headers=rate_limit_result)
        rate_limit_result["X-Correlation-ID"] = cid
        return _response_with_headers(
            {"error": "Book service unavailable", "details": error},
            status=503,
            headers=rate_limit_result,
        )

    cache.set(cache_key, books, timeout=BOOK_LIST_CACHE_TTL)
    rate_limit_result["X-Cache"] = "MISS"
    rate_limit_result["X-Correlation-ID"] = cid
    return _response_with_headers(books, safe=False, headers=rate_limit_result)


@require_GET
def gateway_anti_patterns(request):
    return JsonResponse(
        {
            "title": "API Gateway Anti-Patterns",
            "items": [
                {
                    "problem": "Gateway as mega-service",
                    "impact": "Gateway becomes hard to maintain and blocks feature delivery.",
                    "mitigation": "Keep gateway focused on routing, security, caching, and aggregation only.",
                },
                {
                    "problem": "Single point of failure",
                    "impact": "All traffic fails when gateway is down.",
                    "mitigation": "Run multiple replicas, load balancing, and health probes.",
                },
                {
                    "problem": "No rate limiting",
                    "impact": "Backend services can be overwhelmed by spikes or abuse.",
                    "mitigation": "Apply per-IP or per-API-key throttling and monitor reject rate.",
                },
                {
                    "problem": "No fallback strategy",
                    "impact": "One failing service breaks full client response.",
                    "mitigation": "Return partial data and mark degraded responses.",
                },
                {
                    "problem": "Unbounded cache TTL",
                    "impact": "Stale data can mislead clients.",
                    "mitigation": "Use short TTL, cache headers, and explicit staleness policy.",
                },
            ],
        }
    )


@require_GET
def gateway_circuit_breakers(request):
    cid = _correlation_id(request)
    response = JsonResponse(
        {
            "correlation_id": cid,
            "config": {
                "failure_threshold": CIRCUIT_BREAKER_FAILURE_THRESHOLD,
                "open_seconds": CIRCUIT_BREAKER_OPEN_SECONDS,
            },
            "circuits": _circuit_snapshot(),
        }
    )
    response["X-Correlation-ID"] = cid
    return response


@require_GET
def gateway_cache_reset(request):
    cid = _correlation_id(request)
    cache.clear()
    response = JsonResponse(
        {
            "message": "Gateway cache cleared",
            "correlation_id": cid,
        }
    )
    response["X-Correlation-ID"] = cid
    return response
