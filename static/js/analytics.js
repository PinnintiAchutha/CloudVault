/* CloudVault Chart.js Analytics Renderer */
(function () {
    "use strict";

    window.renderCloudVaultCharts = function (analyticsData) {
        if (!analyticsData || typeof Chart === "undefined") return;

        const catCanvas = document.getElementById("categoryChart");
        if (catCanvas && analyticsData.by_category) {
            const labels = analyticsData.by_category.map((x) => x.category.toUpperCase());
            const values = analyticsData.by_category.map((x) => x.total_bytes);
            new Chart(catCanvas, {
                type: "doughnut",
                data: {
                    labels: labels.length ? labels : ["Empty"],
                    datasets: [{
                        data: values.length ? values : [1],
                        backgroundColor: ["#2563eb", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899", "#64748b"],
                    }],
                },
                options: { responsive: true, plugins: { legend: { position: "bottom" } } },
            });
        }

        const trendCanvas = document.getElementById("activityTrendChart");
        if (trendCanvas && analyticsData.activity_trend) {
            new Chart(trendCanvas, {
                type: "line",
                data: {
                    labels: analyticsData.activity_trend.labels,
                    datasets: [
                        {
                            label: "Uploads",
                            data: analyticsData.activity_trend.uploads,
                            borderColor: "#2563eb",
                            tension: 0.3,
                        },
                        {
                            label: "Downloads",
                            data: analyticsData.activity_trend.downloads,
                            borderColor: "#10b981",
                            tension: 0.3,
                        },
                    ],
                },
                options: { responsive: true },
            });
        }
    };
})();
