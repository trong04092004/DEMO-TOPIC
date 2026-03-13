from django.db import models

class Review(models.Model):

    book_id = models.IntegerField()
    user_name = models.CharField(max_length=100)
    rating = models.IntegerField()
    comment = models.TextField()

    def __str__(self):
        return self.user_name