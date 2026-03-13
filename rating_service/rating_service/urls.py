
from django.contrib import admin
from django.urls import path

from rating.views import get_rating, rating_list

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', rating_list),

    path('api/ratings/<int:book_id>/', get_rating),
]
