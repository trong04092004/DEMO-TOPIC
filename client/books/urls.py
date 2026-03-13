from django.urls import path
from .views import book_detail, home

urlpatterns = [

    path('book/<int:book_id>/', book_detail),
    path("", home),
]