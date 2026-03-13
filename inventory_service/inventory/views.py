from django.http import JsonResponse
from .models import Inventory
from django.shortcuts import render
def get_inventory_by_book(request, book_id):

    try:

        item = Inventory.objects.get(book_id=book_id)

        data = {
            "book_id": item.book_id,
            "stock": item.stock
        }

        return JsonResponse(data)

    except Inventory.DoesNotExist:

        return JsonResponse({"error": "Inventory not found"}, status=404)
def get_inventory(request):

    items = Inventory.objects.all().values()

    return JsonResponse(list(items), safe=False)
def inventory_list(request):

    items = Inventory.objects.all()

    return render(request, "inventory/index.html", {"items": items})