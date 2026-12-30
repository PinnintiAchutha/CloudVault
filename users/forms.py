"""Forms for user profile and preferences."""
from __future__ import annotations

from django import forms


class UserProfileForm(forms.Form):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    department = forms.CharField(max_length=120, required=False)
    job_title = forms.CharField(max_length=120, required=False)
    phone_number = forms.CharField(max_length=32, required=False)
    location = forms.CharField(max_length=120, required=False)
    bio = forms.CharField(widget=forms.Textarea, max_length=1000, required=False)


class UserPreferencesForm(forms.Form):
    theme = forms.ChoiceField(choices=[("light", "Light"), ("dark", "Dark")])
    default_view_mode = forms.ChoiceField(choices=[("list", "List"), ("grid", "Grid")])
    items_per_page = forms.IntegerField(min_value=10, max_value=100)
    timezone_name = forms.CharField(max_length=64)
    show_hidden_files = forms.BooleanField(required=False)
    notify_on_share = forms.BooleanField(required=False)
    notify_on_upload = forms.BooleanField(required=False)
    notify_on_quota_warning = forms.BooleanField(required=False)
