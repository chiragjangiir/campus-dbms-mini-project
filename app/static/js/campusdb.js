/* CampusDB lightweight client helpers */

document.addEventListener("DOMContentLoaded", () => {
  // Bulk attendance selector helper
  const markAllButtons = document.querySelectorAll("[data-mark-all]");
  markAllButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetStatus = btn.getAttribute("data-mark-all");
      const radios = document.querySelectorAll(`input[type="radio"][value="${targetStatus}"]`);
      radios.forEach((radio) => {
        radio.checked = true;
      });
    });
  });

  // Auto-dismiss non-error flash alerts after 6 seconds
  const alerts = document.querySelectorAll(".alert-dismissible.auto-fade");
  alerts.forEach((el) => {
    setTimeout(() => {
      if (window.bootstrap && window.bootstrap.Alert) {
        const instance = window.bootstrap.Alert.getOrCreateInstance(el);
        instance.close();
      }
    }, 6000);
  });
});
