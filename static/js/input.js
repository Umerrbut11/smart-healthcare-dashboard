/* Live BMI preview while typing, and show the chosen file name. */
(function () {
    "use strict";
    var weight = document.getElementById("id_weight");
    var height = document.getElementById("id_height");
    var preview = document.getElementById("bmi-preview");

    function update() {
        var w = parseFloat(weight.value), h = parseFloat(height.value);
        preview.replaceChildren();
        if (!(w > 0 && h > 0)) return;
        var bmi = w / Math.pow(h / 100, 2);
        var band = bmi < 18.5 ? ["Underweight", "warn"] : bmi < 25 ? ["Healthy", "good"] : bmi < 30 ? ["Overweight", "warn"] : ["Obese", "bad"];
        var text = document.createElement("span");
        text.textContent = "BMI " + bmi.toFixed(1) + " · ";
        var tag = document.createElement("strong");
        tag.className = "bmi-" + band[1];
        tag.textContent = band[0];
        preview.append(text, tag);
    }
    if (weight && height && preview) {
        weight.addEventListener("input", update);
        height.addEventListener("input", update);
        update();
    }

    var file = document.getElementById("id_file");
    var label = document.getElementById("file-name");
    if (file && label) {
        file.addEventListener("change", function () {
            label.textContent = file.files.length ? file.files[0].name : "Click to choose a file";
        });
    }
})();
