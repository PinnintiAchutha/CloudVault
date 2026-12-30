/* CloudVault Core Frontend Utilities */
(function () {
    "use strict";

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== "") {
            const cookies = document.cookie.split(";");
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === name + "=") {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    window.CloudVault = {
        csrfToken: function () {
            return getCookie("csrftoken");
        },
        apiFetch: async function (url, options = {}) {
            const headers = options.headers || {};
            if (!headers["X-CSRFToken"]) {
                headers["X-CSRFToken"] = this.csrfToken();
            }
            if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
                headers["Content-Type"] = "application/json";
            }
            const resp = await fetch(url, { ...options, headers });
            if (!resp.ok) {
                const err = await resp.json().catch(() => ({ detail: resp.statusText }));
                throw new Error(err.detail || "Request failed");
            }
            return resp;
        },
        toggleFavorite: async function (fileId, btnEl) {
            const resp = await this.apiFetch(`/files/api/items/${fileId}/favorite/`, { method: "POST" });
            const data = await resp.json();
            if (btnEl) {
                const icon = btnEl.querySelector("i");
                if (icon) {
                    icon.className = data.favorited ? "bi bi-star-fill text-warning" : "bi bi-star";
                }
            }
        },
    };

    document.addEventListener("DOMContentLoaded", function () {
        const themeBtn = document.getElementById("themeToggleBtn");
        if (themeBtn) {
            themeBtn.addEventListener("click", async function () {
                try {
                    const resp = await window.CloudVault.apiFetch("/users/api/preferences/toggle-theme/", {
                        method: "POST",
                    });
                    const data = await resp.json();
                    document.documentElement.setAttribute("data-bs-theme", data.theme);
                    const icon = themeBtn.querySelector("i");
                    if (icon) {
                        icon.className = data.theme === "dark" ? "bi bi-sun" : "bi bi-moon-stars";
                    }
                } catch (e) {
                    console.error("Theme toggle failed:", e);
                }
            });
        }

        const sidebarBtn = document.getElementById("sidebarToggleBtn");
        const sidebar = document.getElementById("cvSidebar");
        if (sidebarBtn && sidebar) {
            sidebarBtn.addEventListener("click", function () {
                sidebar.classList.toggle("show");
            });
        }
    });
})();
