from django.db import models

class Inventory(models.Model):

    book_id = models.IntegerField()
    stock = models.IntegerField()
    warehouse = models.CharField(max_length=100)

    def __str__(self):
        return f"Book {self.book_id} - {self.stock}"