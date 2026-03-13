from django.contrib import admin
from django.urls import path
from review.views import review_list,get_reviews

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', review_list),

    path('api/reviews/<int:book_id>/', get_reviews),
]