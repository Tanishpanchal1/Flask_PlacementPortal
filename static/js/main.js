document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.getElementById("sidebar");
    const toggle = document.getElementById("runicSidebarToggle");

    if (sidebar && toggle) {
        toggle.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });
    }

    const elements = document.querySelectorAll(".mana-reveal");
    const observer = new IntersectionObserver(
        (entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("mana-visible");
                    observer.unobserve(entry.target);
                }
            });
        },
        { threshold: 0.12 }
    );

    elements.forEach((el) => observer.observe(el));

    const signUpButton = document.getElementById("authSignUp");
    const signInButton = document.getElementById("authSignIn");
    const authContainer = document.getElementById("authSwitchContainer");

    if (authContainer && signUpButton && signInButton) {
        signUpButton.addEventListener("click", () => {
            authContainer.classList.add("right-panel-active");
        });

        signInButton.addEventListener("click", () => {
            authContainer.classList.remove("right-panel-active");
        });
    }
});
