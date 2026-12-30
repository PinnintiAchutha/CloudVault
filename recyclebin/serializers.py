"""DRF serializers for recycle bin items."""
from __future__ import annotations

from rest_framework import serializers

from core.utils import format_bytes
from recyclebin.models import TrashItem


class TrashItemSerializer(serializers.ModelSerializer):
    size_display = serializers.SerializerMethodField()
    is_in_trash = serializers.ReadOnlyField()

    class Meta:
        model = TrashItem
        fields = [
            "id",
            "item_type",
            "item_id",
            "item_name",
            "size_bytes",
            "size_display",
            "scheduled_purge_at",
            "restored_at",
            "permanently_deleted_at",
            "is_in_trash",
            "created_at",
        ]

    def get_size_display(self, obj: TrashItem) -> str:
        return format_bytes(obj.size_bytes)
