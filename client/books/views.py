import requests
import os
from django.shortcuts import render

API_GATEWAY = os.getenv("API_GATEWAY_URL", "http://api-gateway:8000")


def book_detail(request, book_id):

    data = requests.get(
        f"{API_GATEWAY}/api/book/{book_id}"
    ).json()

    return render(request, "books/book_detail.html", data)
def home(request):

    books = requests.get(
        f"{API_GATEWAY}/api/books/"
    ).json()

    return render(
        request,
        "books/home.html",
        {"books": books}
    )