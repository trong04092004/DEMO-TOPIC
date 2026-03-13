from django.urls import path
from gateway.views import (
    dashboard,
    book_detail,
    book_detail_fast,
    book_detail_full,
    book_page,
    books_list,
    gateway_anti_patterns,
    gateway_cache_reset,
    gateway_circuit_breakers,
)

urlpatterns = [

    path('', dashboard),

    path('api/book/<int:book_id>/', book_detail),
    path('api/book/<int:book_id>/fast/', book_detail_fast),
    path('api/book/<int:book_id>/full/', book_detail_full),

    path('book/<int:book_id>/', book_page),
    path("api/books/", books_list),
    path("api/gateway/anti-patterns/", gateway_anti_patterns),
    path("api/gateway/circuit-breakers/", gateway_circuit_breakers),
    path("api/gateway/cache/reset/", gateway_cache_reset),

]