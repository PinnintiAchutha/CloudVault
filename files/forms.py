"""Forms for file upload and metadata editing."""
from __future__ import annotations

from django import forms


class FileUploadForm(forms.Form):
    file = forms.FileField()
    folder_id = forms.UUIDField(required=False)
    description = forms.CharField(max_length=1000, required=False)


class FileRenameForm(forms.Form):
    name = forms.CharField(max_length=255)
