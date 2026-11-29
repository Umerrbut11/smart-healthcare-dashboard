(function () {
    "use strict";
    var config = JSON.parse(document.getElementById("reminder-config").textContent);
    var countdown = document.getElementById("countdown");

    function minutesUntil(hhmm) {
        var parts = hhmm.split(":").map(Number);
        var now = new Date();
        var target = new Date(now);
        target.setHours(parts[0], parts[1], 0, 0);
        if (target <= now) target.setDate(target.getDate() + 1);
        return Math.round((target - now) / 60000);
    }

    function tick() {
        if (!config.enabled) { countdown.textContent = "Reminder is off"; return; }
        var left = minutesUntil(config.time);
        countdown.textContent = left >= 60 ? Math.floor(left / 60) + " h " + (left % 60) + " min" : left + " min";
        var now = new Date();
        var hhmm = String(now.getHours()).padStart(2, "0") + ":" + String(now.getMinutes()).padStart(2, "0");
        if (hhmm === config.time) {
            document.getElementById("reminder-banner").classList.remove("d-none");
            if (config.notify && window.Notification && Notification.permission === "granted") {
                new Notification("Smart Health", { body: "Time to log your health data!" });
            }
        }
    }
    if (config.enabled && config.notify && window.Notification && Notification.permission === "default") {
        Notification.requestPermission();
    }
    tick();
    setInterval(tick, 30000);
})();
