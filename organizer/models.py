
from django.db import models
from django.contrib.auth.models import User

class OrganizeHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    organized_at = models.DateTimeField(auto_now_add=True)
    file_count = models.IntegerField(default=0)
    method = models.CharField(max_length=50, default="General")

    def __str__(self):
        return f"{self.user.username} - {self.organized_at}"
