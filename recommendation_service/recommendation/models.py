from django.db import models

class Recommendation(models.Model):

    user_id = models.IntegerField()
    book_id = models.IntegerField()
    score = models.FloatField()

    def __str__(self):
        return f"User {self.user_id} -> Book {self.book_id}"