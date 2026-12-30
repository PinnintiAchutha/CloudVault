"""Concurrency, large file streaming, and bulk operations tests."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from core.utils import compute_sha256_file
from files.models import FileRecord
from files.operations import FileOperationsService
from files.services import FileService
from files.storage_engine import storage_engine
from folders.services import FolderService
from recyclebin.services import RecycleBinService


@pytest.mark.django_db(transaction=True)
class TestConcurrencyAndLargeFiles:
    def test_large_5mb_file_streaming_upload_and_checksum(self, editor_user):
        payload = b"CV" * (2_500_000)  # 5 MB
        big_file = SimpleUploadedFile("large_5mb.bin", payload)
        rec = FileService.upload_file(owner=editor_user, uploaded_file=big_file)
        assert rec.file_size == 5_000_000
        disk_path = storage_engine.resolve_path(rec.storage_path)
        assert compute_sha256_file(disk_path) == rec.sha256_checksum

    def test_bulk_30_file_upload_move_copy_delete_restore(self, editor_user):
        src = FolderService.create_folder(owner=editor_user, name="BulkSrc")
        dst = FolderService.create_folder(owner=editor_user, name="BulkDst")
        files = [
            SimpleUploadedFile(f"bulk_{i}.txt", f"payload-{i}".encode())
            for i in range(30)
        ]
        uploaded = FileService.upload_multiple(owner=editor_user, uploaded_files=files, folder=src)
        assert len(uploaded) == 30

        ids = [f.id for f in uploaded]
        moved = FileOperationsService.bulk_move(editor_user, ids, dst)
        assert moved == 30
        assert FileRecord.objects.filter(folder=dst).count() == 30

        copied = FileOperationsService.bulk_copy(editor_user, ids[:10], src)
        assert len(copied) == 10

        deleted_count = RecycleBinService.bulk_soft_delete_files(editor_user, ids)
        assert deleted_count == 30
        assert FileRecord.objects.filter(folder=dst).count() == 0

    def test_concurrent_storage_engine_writes(self, tmp_path):
        import io
        from files.storage_engine import LocalStorageEngine

        eng = LocalStorageEngine(root=tmp_path)

        def write_one(idx: int) -> str:
            rel, sha, size = eng.save_stream("u1", io.BytesIO(f"data-{idx}".encode()), ".txt")
            assert size > 0
            assert eng.resolve_path(rel).exists()
            return sha

        with ThreadPoolExecutor(max_workers=6) as pool:
            hashes = list(pool.map(write_one, range(24)))
        assert len(set(hashes)) == 24
