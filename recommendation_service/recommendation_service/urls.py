from django.contrib import admin
from django.urls import path
from recommendation.views import recommendation_list,get_recommendations

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', recommendation_list),

    path('api/recommend/<int:book_id>/', get_recommendations),
]