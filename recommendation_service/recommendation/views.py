from django.shortcuts import render
from django.http import JsonResponse
from .models import Recommendation


def get_recommendations(request, book_id):

    items = Recommendation.objects.filter(book_id=book_id)

    data = []

    for item in items:
        data.append({
            "user_id": item.user_id,
            "book_id": item.book_id,
            "score": item.score
        })

    return JsonResponse(data, safe=False)


def recommendation_list(request):

    recommendations = Recommendation.objects.all()

    return render(
        request,
        "recommendation/index.html",
        {"recommendations": recommendations}
    )