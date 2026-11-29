/* Small helpers used on every page (no inline scripts, so the CSP can block injected code). */
(function () {
    "use strict";

    // Ask before destructive actions: <form data-confirm="Delete this record?">
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (!window.confirm(form.dataset.confirm)) event.preventDefault();
        });
    });

    // Progress bars: width comes from data-width (no inline styles needed).
    document.querySelectorAll("[data-width]").forEach(function (bar) {
        var value = Math.max(0, Math.min(100, Number(bar.dataset.width) || 0));
        requestAnimationFrame(function () { bar.style.width = value + "%"; });
    });

    // Mobile menu
    var toggle = document.querySelector("[data-toggle-nav]");
    if (toggle) {
        toggle.addEventListener("click", function () {
            document.getElementById("sidebar").classList.toggle("open");
        });
    }

    // Auto-hide success messages after a few seconds
    document.querySelectorAll(".alert-success").forEach(function (alert) {
        setTimeout(function () {
            if (window.bootstrap) window.bootstrap.Alert.getOrCreateInstance(alert).close();
        }, 5000);
    });
})();

/* Risk ring: fill the circle to the model's confidence. */
(function () {
    document.querySelectorAll(".risk-ring").forEach(function (ring) {
        var fill = ring.querySelector("[data-width]");
        var p = fill ? Math.max(0, Math.min(100, Number(fill.dataset.width) || 0)) : 0;
        ring.style.setProperty("--p", p + "%");
    });
})();
