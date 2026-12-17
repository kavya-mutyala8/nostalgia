document.addEventListener("DOMContentLoaded", function () {
  var card = document.querySelector(".tracking-card");
  if (!card) return;

  var orderId = card.getAttribute("data-order-id");
  var fallbackStatus = card.getAttribute("data-status") || "placed";
  var DEFAULT_STEPS = ["placed", "packed", "out_for_delivery", "delivered"];
  var stepEls = Array.prototype.slice.call(
    document.querySelectorAll("#progress-stepper .step"),
  );
  var live = document.querySelector(".track-live");

  function normalise(s) {
    return String(s || "")
      .toLowerCase()
      .trim()
      .replace(/\s+/g, "_");
  }

  function applyStepperState(status, steps) {
    steps = steps && steps.length ? steps : DEFAULT_STEPS;
    var current = normalise(status);
    var cancelled = current === "cancelled";
    card.classList.toggle("is-cancelled", cancelled);

    var idx = steps.indexOf(current);
    if (current === "paid") idx = 0;

    stepEls.forEach(function (el, i) {
      el.classList.remove("completed", "active");
      if (cancelled) {
        if (i === 0) el.classList.add("completed");
        return;
      }
      if (i < idx) el.classList.add("completed");
      else if (i === idx) el.classList.add("active");
    });

    var pill = document.querySelector(".status-pill");
    if (pill) pill.textContent = current.replace(/_/g, " ");

    if (live) {
      if (current === "delivered")
        live.textContent = "Delivered \u2014 enjoy the flashback.";
      else if (cancelled) live.textContent = "This order was cancelled.";
      else live.textContent = "Live status \u00b7 checking every 5 seconds";
    }
  }

  applyStepperState(fallbackStatus, DEFAULT_STEPS);
  var timer = null;

  async function refresh() {
    try {
      var res = await fetch("/api/orders/" + encodeURIComponent(orderId), {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      if (res.status === 401 || res.status === 404) {
        if (timer) clearInterval(timer);
        return;
      }
      if (!res.ok) return;
      var data = await res.json();
      var status = (data.order && data.order.status) || fallbackStatus;
      applyStepperState(status, data.steps || DEFAULT_STEPS);
      var n = normalise(status);
      if ((n === "delivered" || n === "cancelled") && timer)
        clearInterval(timer);
    } catch (err) {
      // Keep last known state
    }
  }

  refresh();
  timer = setInterval(refresh, 5000);
  window.addEventListener("beforeunload", function () {
    if (timer) clearInterval(timer);
  });
});
