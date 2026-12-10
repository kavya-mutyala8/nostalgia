document.addEventListener("DOMContentLoaded", async () => {
  const card = document.querySelector(".tracking-card");
  if (!card) return;

  const orderId = card.dataset.orderId;
  const fallbackStatus = card.dataset.status || "placed";

  function applyStepperState(status, steps) {
    const normalized = status.toLowerCase().replace(/\s+/g, "_");
    const activeIndex = steps.indexOf(normalized);
    const stepElements = document.querySelectorAll("#progress-stepper .step");

    stepElements.forEach((el, idx) => {
      el.classList.remove("completed", "active");
      if (idx < activeIndex) {
        el.classList.add("completed");
      } else if (idx === activeIndex) {
        el.classList.add("active");
      }
    });
  }

  const defaultSteps = ["placed", "packed", "out_for_delivery", "delivered"];
  applyStepperState(fallbackStatus, defaultSteps);

  try {
    const res = await fetch(`/api/orders/${orderId}`);
    if (res.ok) {
      const data = await res.json();
      applyStepperState(data.order.status, data.steps || defaultSteps);
    }
  } catch (err) {
    console.error("Could not refresh order status:", err);
  }
});
