from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    first_name = None
    last_name = None

    class Meta(AbstractUser.Meta):
        swappable = "AUTH_USER_MODEL"
        verbose_name = "utente"
        verbose_name_plural = "utenti"

    def get_full_name(self):
        return self.username

    def get_short_name(self):
        return self.username
