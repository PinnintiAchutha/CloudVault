/* CloudVault Drag-and-Drop Multi-File Uploader */
(function () {
    "use strict";

    document.addEventListener("DOMContentLoaded", function () {
        const dropzone = document.getElementById("cvDropzone");
        const fileInput = document.getElementById("cvFileInput");
        const progressWrap = document.getElementById("cvUploadProgressWrap");
        const progressBar = document.getElementById("cvUploadProgressBar");
        const statusText = document.getElementById("cvUploadStatus");

        if (!dropzone || !fileInput) return;

        const folderId = dropzone.dataset.folderId || "";

        dropzone.addEventListener("click", () => fileInput.click());
        dropzone.addEventListener("dragover", (e) => {
            e.preventDefault();
            dropzone.classList.add("dragover");
        });
        dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
        dropzone.addEventListener("drop", (e) => {
            e.preventDefault();
            dropzone.classList.remove("dragover");
            if (e.dataTransfer.files.length > 0) {
                uploadFiles(e.dataTransfer.files);
            }
        });
        fileInput.addEventListener("change", () => {
            if (fileInput.files.length > 0) {
                uploadFiles(fileInput.files);
            }
        });

        function uploadFiles(files) {
            const formData = new FormData();
            for (let i = 0; i < files.length; i++) {
                formData.append("files", files[i]);
            }
            if (folderId) {
                formData.append("folder", folderId);
            }

            if (progressWrap) progressWrap.classList.remove("d-none");
            if (statusText) statusText.textContent = `Uploading ${files.length} file(s)...`;

            const xhr = new XMLHttpRequest();
            xhr.open("POST", "/files/api/items/", true);
            xhr.setRequestHeader("X-CSRFToken", window.CloudVault.csrfToken());

            xhr.upload.onprogress = function (e) {
                if (e.lengthComputable && progressBar) {
                    const pct = Math.round((e.loaded / e.total) * 100);
                    progressBar.style.width = pct + "%";
                    progressBar.textContent = pct + "%";
                }
            };
            xhr.onload = function () {
                if (xhr.status >= 200 && xhr.status < 300) {
                    if (statusText) statusText.textContent = "Upload complete! Reloading...";
                    window.location.reload();
                } else {
                    if (statusText) statusText.textContent = "Upload failed: " + xhr.responseText;
                }
            };
            xhr.send(formData);
        }
    });
})();
