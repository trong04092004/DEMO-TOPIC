from django.http import JsonResponse
from .models import Book
from django.shortcuts import render


# API lấy 1 book
def get_book(request, book_id):

    try:
        book = Book.objects.get(id=book_id)

        data = {
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "price": book.price
        }

        return JsonResponse(data)

    except Book.DoesNotExist:
        return JsonResponse({"error": "Book not found"}, status=404)


# API lấy danh sách books
def book_list_api(request):

    books = Book.objects.all()

    data = []

    for book in books:
        data.append({
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "price": book.price
        })

    return JsonResponse(data, safe=False)


# trang HTML
def book_list(request):
    books = Book.objects.all()
    return render(request, "books/index.html", {"books": books})