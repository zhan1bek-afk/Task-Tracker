(function () {
  "use strict";

  var root = document.documentElement;

  // Переключение светлой/тёмной темы (запоминается в браузере).
  var themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {
        localStorage.setItem("theme", next);
      } catch (e) {}
    });
  }

  // Боковая панель на узких экранах.
  var menuToggle = document.getElementById("menu-toggle");
  var sidebar = document.getElementById("sidebar");
  if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", function () {
      sidebar.classList.toggle("open");
    });
  }

  // Смена статуса задачи отправляется сразу после выбора.
  document.querySelectorAll("[data-autosubmit]").forEach(function (element) {
    element.addEventListener("change", function () {
      element.form.submit();
    });
  });

  // Уведомления исчезают через несколько секунд.
  document.querySelectorAll("[data-dismiss]").forEach(function (alert) {
    setTimeout(function () {
      alert.classList.add("alert--hidden");
    }, 5000);
  });
})();
