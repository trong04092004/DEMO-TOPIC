from django.db import models

class Price(models.Model):

    book_id = models.IntegerField()
    price = models.FloatField()
    discount = models.IntegerField()

    def final_price(self):
        return self.price * (100 - self.discount) / 100