from django.shortcuts import render
from .models import Rating
from django.http import JsonResponse
from .models import Rating


def get_rating(request, book_id):

    try:

        rating = Rating.objects.get(book_id=book_id)

        data = {
            "book_id": rating.book_id,
            "average_rating": rating.average_rating,
            "total_reviews": rating.total_reviews
        }

        return JsonResponse(data)

    except Rating.DoesNotExist:

        return JsonResponse({"error": "Rating not found"}, status=404)
def rating_list(request):

    ratings = Rating.objects.all()

    return render(request,
                  "rating/index.html",
                  {"ratings": ratings})