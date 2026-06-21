from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to="profile_avatars/", blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mazzi_userprofile'
        ordering = ["user__username"]

    def __str__(self):
        return f"Profilo di {self.user.username}"
