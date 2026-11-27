console.log("Library Management System loaded");

document.addEventListener("DOMContentLoaded", function () {
    const alerts = document.querySelectorAll(".alert");

    setTimeout(function () {
        alerts.forEach(function (alert) {
            alert.style.opacity = "0";
            alert.style.transition = "opacity 0.5s";
        });
    }, 4000);
});
