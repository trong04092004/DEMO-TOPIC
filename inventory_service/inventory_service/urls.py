from django.contrib import admin
from django.urls import path
from inventory.views import get_inventory
from inventory.views import inventory_list,get_inventory_by_book
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', inventory_list),

    path('api/inventory/', get_inventory),

    path('api/inventory/<int:book_id>/', get_inventory_by_book),
]