from django.shortcuts import render
from .models import Price
from django.http import JsonResponse
from .models import Price


def get_price(request, book_id):

    try:

        price = Price.objects.get(book_id=book_id)

        data = {
            "book_id": price.book_id,
            "price": price.price,
            "discount": price.discount,
            "final_price": price.price * (100 - price.discount) / 100
        }

        return JsonResponse(data)

    except Price.DoesNotExist:

        return JsonResponse({"error": "Price not found"}, status=404)
def price_list(request):

    prices = Price.objects.all()

    return render(request,
                  "pricing/index.html",
                  {"prices": prices})