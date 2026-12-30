"""Forms for folder creation and renaming."""
from __future__ import annotations

from django import forms


class FolderCreateForm(forms.Form):
    name = forms.CharField(max_length=150)
    parent_id = forms.UUIDField(required=False)
    description = forms.CharField(max_length=500, required=False)
    color = forms.CharField(max_length=16, required=False, initial="#3b82f6")


class FolderRenameForm(forms.Form):
    name = forms.CharField(max_length=150)
