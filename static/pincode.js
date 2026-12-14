document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("pincode-form");
  const input = document.getElementById("pincode-input");
  const statusEl = document.getElementById("pincode-status");
  const resetBtn = document.getElementById("pincode-reset-btn");

  if (!form || !input || !statusEl) return;

  function findProductGrid() {
    return (
      document.querySelector("[data-products]") ||
      document.getElementById("product-grid") ||
      document.querySelector(".rail")
    );
  }

  function renderGridProducts(products) {
    const grid = findProductGrid();
    if (!grid) return;

    grid.innerHTML = "";
    if (!products.length) {
      const emptyMsg = document.createElement("p");
      emptyMsg.className = "empty-stock-msg";
      emptyMsg.textContent =
        "All snacks are currently out of stock at this dark store.";
      grid.appendChild(emptyMsg);
      return;
    }

    products.forEach((p) => {
      const card = document.createElement("article");
      card.className = "product-card";

      const title = document.createElement("h3");
      title.textContent = p.name;

      const meta = document.createElement("p");
      meta.textContent = `${p.brand} • ${p.era} • ${p.taste}`;

      const story = document.createElement("p");
      story.textContent = p.story;

      const price = document.createElement("p");
      price.className = "price";
      price.textContent = `₹${Number(p.price).toFixed(2)}`;

      card.append(title, meta, story, price);
      grid.appendChild(card);
    });
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const rawValue = input.value;

    if (!/^[0-9]{6}$/.test(rawValue)) {
      statusEl.textContent =
        "Enter a valid 6-digit numeric pincode (no spaces or letters).";
      statusEl.dataset.state = "error";
      return;
    }

    try {
      const res = await fetch(
        `/api/availability?pincode=${encodeURIComponent(rawValue)}`,
      );
      const data = await res.json();

      if (!res.ok) {
        statusEl.textContent =
          data.message || data.error || "We don't deliver here yet";
        statusEl.dataset.state = "error";
        renderGridProducts([]);
        return;
      }

      statusEl.textContent = `Delivering from ${data.store.name} (${data.products.length} snacks in stock — simulated)`;
      statusEl.dataset.state = "ok";
      renderGridProducts(data.products);
    } catch (err) {
      statusEl.textContent = "Unable to check pincode right now.";
      statusEl.dataset.state = "error";
    }
  });

  if (resetBtn) {
    resetBtn.addEventListener("click", async () => {
      input.value = "";
      statusEl.textContent = "";
      delete statusEl.dataset.state;
      const res = await fetch("/api/products");
      if (res.ok) {
        const allProducts = await res.json();
        renderGridProducts(allProducts);
      }
    });
  }
});
