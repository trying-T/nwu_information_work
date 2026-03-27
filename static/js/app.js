document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
        const message = form.getAttribute("data-confirm") || "确认继续该操作吗？";
        if (!window.confirm(message)) {
            event.preventDefault();
        }
    });
});
