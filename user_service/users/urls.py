from django.urls import path
from .views import index, user_list, create_user

urlpatterns = [
    path('', index),   # trang chủ
    path("users/", user_list),
    path("users/create/", create_user),

]