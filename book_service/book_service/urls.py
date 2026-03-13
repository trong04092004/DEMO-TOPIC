from django.contrib import admin
from django.urls import path
from books.views import get_book, book_list, book_list_api

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', book_list),
    path('api/books/', book_list_api),
    path('api/books/<int:book_id>/', get_book),
]