(function () {
  const KEY = "theme";
  const root = document.documentElement;

  function current() {
    return root.classList.contains("light") ? "light" : "dark";
  }

  function apply(theme) {
    root.classList.remove("light", "dark");
    root.classList.add(theme);
    try {
      localStorage.setItem(KEY, theme);
    } catch (_) {}

    document.querySelectorAll("[data-theme-set]").forEach((btn) => {
      const on = btn.getAttribute("data-theme-set") === theme;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  if (!root.classList.contains("light") && !root.classList.contains("dark")) {
    let theme = "dark";
    try {
      theme = localStorage.getItem(KEY) || "dark";
    } catch (_) {}
    apply(theme);
  } else {
    apply(current());
  }

  document.querySelectorAll("[data-theme-set]").forEach((btn) => {
    btn.addEventListener("click", () => {
      apply(btn.getAttribute("data-theme-set"));
    });
  });
})();
