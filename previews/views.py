"""Web and DRF API views for document previews."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from files.models import FileRecord
from previews.services import PreviewService


@login_required
def file_preview_page(request, file_id):
    file_record = get_object_or_404(FileRecord, id=file_id)
    page = int(request.GET.get("page", 1)) if str(request.GET.get("page", "1")).isdigit() else 1
    result = PreviewService.get_file_preview(request.user, file_record, page=page)
    comments = []
    try:
        from collaboration.models import DocumentComment

        comments = DocumentComment.objects.filter(file=file_record).select_related("author")
    except Exception:
        pass

    return render(
        request,
        "previews/preview.html",
        {
            "file": file_record,
            "preview_payload": result,
            "preview": result["preview"],
            "comments": comments,
        },
    )


class FilePreviewAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        file_record = get_object_or_404(FileRecord, id=file_id)
        page = int(request.query_params.get("page", 1)) if str(request.query_params.get("page", "1")).isdigit() else 1
        return Response(PreviewService.get_file_preview(request.user, file_record, page=page))
