document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("pincode-form");
  var input = document.getElementById("pincode-input");
  var statusEl = document.getElementById("pincode-status");
  var resetBtn = document.getElementById("pincode-reset-btn");
  if (!form || !input || !statusEl) return;

  var PIN = /^[0-9]{6}$/;

  function setStatus(text, state) {
    statusEl.textContent = text || "";
    if (state) statusEl.setAttribute("data-state", state);
    else statusEl.removeAttribute("data-state");
  }

  var ss = function () {
    return window.SS || null;
  };

  input.addEventListener("input", function () {
    var cleaned = input.value.replace(/\D/g, "").slice(0, 6);
    if (cleaned !== input.value) input.value = cleaned;
    if (statusEl.getAttribute("data-state") === "error") setStatus("", null);
  });

  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    var code = input.value.trim();
    if (!PIN.test(code)) {
      setStatus(
        "Enter a 6-digit pincode \u2014 numbers only, no spaces or letters.",
        "error",
      );
      input.focus();
      return;
    }

    setStatus("Checking delivery to " + code + "\u2026", "loading");
    try {
      var res = await fetch(
        "/api/availability?pincode=" + encodeURIComponent(code),
        {
          headers: { Accept: "application/json" },
        },
      );
      var data = await res.json().catch(function () {
        return {};
      });

      if (res.status === 400) {
        setStatus(data.error || "That pincode does not look right.", "error");
        return;
      }
      if (res.status === 404) {
        setStatus(
          (data.message || "We don't deliver here yet") +
            " \u00b7 " +
            code +
            " is not in a dark-store zone.",
          "error",
        );
        if (ss() && typeof ss().clearAvailability === "function")
          ss().clearAvailability();
        return;
      }
      if (!res.ok) {
        setStatus(
          "Could not check that pincode right now. Try again.",
          "error",
        );
        return;
      }

      var products = data.products || [];
      var storeName = (data.store && data.store.name) || "your dark store";
      if (!products.length) {
        setStatus(
          storeName + " is live, but every snack is out of stock here today.",
          "error",
        );
        if (ss() && typeof ss().applyAvailability === "function")
          ss().applyAvailability(code, storeName, []);
        return;
      }

      setStatus(
        "Delivering from " +
          storeName +
          " \u00b7 " +
          products.length +
          (products.length === 1 ? " snack" : " snacks") +
          " in stock (simulated)",
        "ok",
      );

      if (ss()) {
        if (typeof ss().applyAvailability === "function")
          ss().applyAvailability(code, storeName, products);
        if (typeof ss().toast === "function") {
          ss().toast(
            "Showing " + products.length + " snacks from " + storeName,
          );
        }
      }
    } catch (err) {
      setStatus("Network error \u2014 is the Flask server running?", "error");
    }
  });

  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      input.value = "";
      setStatus("", null);
      if (ss() && typeof ss().clearAvailability === "function")
        ss().clearAvailability();
      var search = document.getElementById("search");
      if (search) search.value = "";
    });
  }
});
