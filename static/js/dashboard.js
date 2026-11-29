/* Interactive dashboard chart: pick a metric and a time range, hover for exact values. */
(function () {
    "use strict";
    var payload = JSON.parse(document.getElementById("chart-data").textContent);
    var meta = JSON.parse(document.getElementById("chart-meta").textContent);
    var TARGETS = { Food: [1600, 2500], Exercise: [30, null], Water: [2000, null], Sleep: [7, 9], BMI: [18.5, 24.9] };
    var state = { metric: "Food", range: "90" };
    var canvas = document.getElementById("main-chart");
    var chart = null;

    function css(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }

    function pick() {
        // Short ranges use daily values; long ranges use weekly averages so the line stays readable.
        var daily = state.range === "30" || state.range === "90";
        var source = daily ? payload.daily : payload;
        var series = source.series.find(function (s) { return s.name === state.metric; }) || { values: [] };
        var labels = source.labels.slice();
        var values = series.values.slice();
        var keep = state.range === "all" ? labels.length : Math.ceil(Number(state.range) / (daily ? 1 : 7));
        return { labels: labels.slice(-keep), values: values.slice(-keep), daily: daily };
    }

    function stats(values) {
        var nums = values.filter(function (v) { return v !== null; });
        if (!nums.length) return null;
        var sum = nums.reduce(function (a, b) { return a + b; }, 0);
        return { avg: sum / nums.length, min: Math.min.apply(null, nums), max: Math.max.apply(null, nums) };
    }

    function fmt(v) { return (Math.round(v * 10) / 10).toLocaleString(); }

    function render() {
        var data = pick();
        var color = meta.colors[state.metric] || "#2563eb";
        var unit = meta.units[state.metric] || "";
        var ctx = canvas.getContext("2d");
        var gradient = ctx.createLinearGradient(0, 0, 0, canvas.clientHeight || 320);
        gradient.addColorStop(0, color + "55");
        gradient.addColorStop(1, color + "00");

        var target = TARGETS[state.metric] || [null, null];
        var datasets = [{
            label: state.metric, data: data.values, borderColor: color, backgroundColor: gradient,
            fill: true, tension: 0.35, borderWidth: 2.5, pointRadius: 0, pointHoverRadius: 5,
            pointHoverBackgroundColor: color, spanGaps: true,
        }];
        target.forEach(function (value, i) {
            if (value === null) return;
            datasets.push({
                label: i === 0 ? "Healthy minimum" : "Healthy maximum",
                data: data.labels.map(function () { return value; }),
                borderColor: css("--muted") || "#94a3b8", borderDash: [6, 6], borderWidth: 1.2,
                pointRadius: 0, fill: false,
            });
        });

        var grid = css("--grid") || "rgba(15,23,42,0.06)";
        var text = css("--muted") || "#64748b";
        var options = {
            responsive: true, maintainAspectRatio: false, animation: { duration: 450 },
            interaction: { mode: "index", intersect: false },
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        title: function (items) { return (data.daily ? "" : "Week of ") + items[0].label; },
                        label: function (item) { return " " + item.dataset.label + ": " + fmt(item.parsed.y) + " " + unit; },
                    },
                },
            },
            scales: {
                x: { grid: { display: false }, ticks: { color: text, maxTicksLimit: 8, maxRotation: 0 } },
                y: { grid: { color: grid }, ticks: { color: text } },
            },
        };
        if (chart) chart.destroy();
        chart = new window.Chart(canvas, { type: "line", data: { labels: data.labels, datasets: datasets }, options: options });

        var s = stats(data.values);
        var box = document.getElementById("chart-stats");
        box.replaceChildren();
        if (s) {
            [["Average", s.avg], ["Lowest", s.min], ["Highest", s.max]].forEach(function (pair) {
                var item = document.createElement("div");
                item.className = "chart-stat";
                var label = document.createElement("span");
                label.textContent = pair[0];
                var value = document.createElement("strong");
                value.textContent = fmt(pair[1]) + (unit ? " " + unit : "");
                item.append(label, value);
                box.append(item);
            });
        }
        document.getElementById("chart-note").textContent = data.daily
            ? "Daily values. Dashed lines show the healthy range."
            : "Weekly averages. Dashed lines show the healthy range.";
    }

    document.querySelectorAll(".metric-pill").forEach(function (button) {
        button.addEventListener("click", function () {
            document.querySelectorAll(".metric-pill").forEach(function (b) { b.classList.remove("active"); });
            button.classList.add("active");
            state.metric = button.dataset.metric;
            render();
        });
    });
    document.querySelectorAll("[data-range]").forEach(function (button) {
        button.addEventListener("click", function () {
            document.querySelectorAll("[data-range]").forEach(function (b) { b.classList.remove("active"); });
            button.classList.add("active");
            state.range = button.dataset.range;
            render();
        });
    });
    render();
})();
