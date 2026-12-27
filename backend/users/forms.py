from django import forms
from django.core.cache import cache
from unfold.forms import AuthenticationForm

MAX_FAILURES = 5
LOCK_SECONDS = 900


class AdminLoginForm(AuthenticationForm):
    """Wrong passwords in a row close the login of one account for a while."""

    # Our username is a number, and a word in its place would end in an error 500.
    username = forms.IntegerField(label="Telegram ID", min_value=1)

    def clean(self):
        key = f"admin-login:{self.cleaned_data.get('username')}"
        if cache.get(key, 0) >= MAX_FAILURES:
            raise forms.ValidationError("Too many tries. Wait 15 minutes.")
        try:
            data = super().clean()
        except forms.ValidationError:
            cache.add(key, 0, LOCK_SECONDS)
            cache.incr(key)
            raise
        cache.delete(key)
        return data
