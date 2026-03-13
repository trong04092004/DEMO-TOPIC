from django.db import models

class Rating(models.Model):

    book_id = models.IntegerField()
    average_rating = models.FloatField()
    total_reviews = models.IntegerField()