// Theme control (Light/Dark/Auto) + preview form validation.
// Preview forms never submit anywhere; they say so plainly.
(function () {
  "use strict";
  var root = document.documentElement;
  var button = document.getElementById("theme-button");
  var menu = document.getElementById("theme-menu");
  var media = window.matchMedia("(prefers-color-scheme: dark)");

  function applyMode(mode) {
    root.dataset.themeMode = mode;
    root.dataset.theme =
      mode === "auto" ? (media.matches ? "dark" : "light") : mode;
    menu.querySelectorAll("[data-theme-choice]").forEach(function (item) {
      item.setAttribute(
        "aria-checked",
        item.dataset.themeChoice === mode ? "true" : "false"
      );
    });
  }

  function closeMenu() {
    menu.hidden = true;
    button.setAttribute("aria-expanded", "false");
  }

  applyMode(root.dataset.themeMode || "auto");

  button.addEventListener("click", function () {
    var opening = menu.hidden;
    menu.hidden = !opening;
    button.setAttribute("aria-expanded", opening ? "true" : "false");
  });
  menu.querySelectorAll("[data-theme-choice]").forEach(function (item) {
    item.addEventListener("click", function () {
      var mode = item.dataset.themeChoice;
      try {
        localStorage.setItem("tcbg-theme", mode);
      } catch (e) {
        /* storage unavailable; theme still applies for this page */
      }
      applyMode(mode);
      closeMenu();
      button.focus();
    });
  });
  document.addEventListener("click", function (event) {
    if (!menu.hidden && !event.target.closest(".theme-control")) {
      closeMenu();
    }
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !menu.hidden) {
      closeMenu();
      button.focus();
    }
  });
  media.addEventListener("change", function () {
    if (root.dataset.themeMode === "auto") {
      applyMode("auto");
    }
  });

  function money(value) {
    return value % 1 === 0
      ? "$" + value.toLocaleString("en-US")
      : "$" + value.toFixed(2);
  }

  // Deposit estimate on the pre-order form, from catalog-rendered data.
  var productSelect = document.getElementById("po-product");
  var quantityInput = document.getElementById("po-quantity");
  var estimate = document.getElementById("deposit-estimate");
  function updateEstimate() {
    if (!productSelect || !estimate) {
      return;
    }
    var option = productSelect.options[productSelect.selectedIndex];
    var qty = Math.max(1, parseInt(quantityInput.value, 10) || 1);
    var deposit = parseFloat(option.dataset.deposit) * qty;
    var total = parseFloat(option.dataset.price) * qty;
    estimate.textContent =
      "Deposit due to reserve: " +
      money(deposit) +
      " · balance at pickup: " +
      money(total - deposit) +
      " · total " +
      money(total);
  }
  if (productSelect) {
    productSelect.addEventListener("change", updateEstimate);
    quantityInput.addEventListener("input", updateEstimate);
    updateEstimate();
  }

  document
    .querySelectorAll("form[data-preview-form]")
    .forEach(function (form) {
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var status = form.querySelector(".form-status");
        if (!form.checkValidity()) {
          status.className = "form-status is-error";
          status.textContent =
            "Please fill in the required fields — then this preview " +
            "will show you exactly what would be sent.";
          form.reportValidity();
          return;
        }
        status.className = "form-status is-preview";
        status.textContent =
          "Preview only — nothing was sent and no payment was taken. " +
          "When the new site launches, this " +
          form.dataset.previewForm +
          " will go straight to Jim. To reach him today, call " +
          "(614) 806-9234.";
      });
    });
})();
