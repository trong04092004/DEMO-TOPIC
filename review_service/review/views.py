from django.shortcuts import render
from .models import Review
from django.http import JsonResponse
from .models import Review


def get_reviews(request, book_id):

    reviews = Review.objects.filter(book_id=book_id)

    data = []

    for r in reviews:

        data.append({
            "user": r.user_name,
            "rating": r.rating,
            "comment": r.comment
        })

    return JsonResponse(data, safe=False)
def review_list(request):

    reviews = Review.objects.all()

    return render(request,
                  "review/index.html",
                  {"reviews": reviews})