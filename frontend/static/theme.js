document.addEventListener("DOMContentLoaded", () => {
    const toggle = document.getElementById("themeToggle");
    if (!toggle) {
        return;
    }

    const applyTheme = (mode) => {
        if (mode === "dark") {
            document.body.classList.add("theme-dark");
        } else {
            document.body.classList.remove("theme-dark");
        }
    };

    const stored = localStorage.getItem("footchain-theme");
    applyTheme(stored === "dark" ? "dark" : "light");

    const syncToggle = () => {
        const isDark = document.body.classList.contains("theme-dark");
        toggle.textContent = isDark ? "Light mode" : "Dark mode";
        toggle.setAttribute("aria-pressed", String(isDark));
    };

    syncToggle();

    toggle.addEventListener("click", () => {
        const isDark = document.body.classList.toggle("theme-dark");
        localStorage.setItem("footchain-theme", isDark ? "dark" : "light");
        syncToggle();
    });
});

