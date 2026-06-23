from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group

from home.mixins import BootstrapFormMixin
from profiles.models import UserProfile

User = get_user_model()


class HearthstoneUserCreationForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(label="Email", required=True)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.is_staff = False
        if commit:
            user.save()
            UserProfile.objects.get_or_create(user=user)
            group, _ = Group.objects.get_or_create(name="Utente")
            group.user_set.add(user)
        return user
