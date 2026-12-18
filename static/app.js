(function () {
  const $ = (q) => document.querySelector(q);
  const $$ = (q) => [...document.querySelectorAll(q)];
  const el = (tag, attrs, ...kids) => {
    const e = document.createElement(tag);
    for (const k in attrs || {}) {
      if (k === "text") e.textContent = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    e.append(...kids);
    return e;
  };
  const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : "");
  const rs = (n) => "Rs " + Number(n || 0);
  const colour = (c, d) => (/^#[0-9a-f]{3,8}$/i.test(c) ? c : d);
  const PALETTE = [
    ["#FFD3C4", "#A63F2B"],
    ["#DDD6F6", "#54408F"],
    ["#FFE3A0", "#9A5E15"],
    ["#D9E8E4", "#1E5A55"],
    ["#F2DAC8", "#8A4A2A"],
    ["#E8D8D2", "#6E4538"],
    ["#DCE8B8", "#58701F"],
    ["#D2E6CD", "#2F5D3A"],
    ["#FFE0B0", "#9A5A12"],
    ["#F8CCB5", "#A63F2B"],
  ];

  function parseEras(raw) {
    if (Array.isArray(raw)) {
      return raw.map((x) => String(x).trim()).filter(Boolean);
    }
    if (typeof raw !== "string") return [];
    let text = raw.trim();
    if (!text) return [];
    if (text.startsWith("[")) {
      try {
        const parsed = JSON.parse(text.replace(/'/g, '"'));
        if (Array.isArray(parsed)) {
          return parsed.map((x) => String(x).trim()).filter(Boolean);
        }
      } catch (e) {}
      text = text.replace(/^\[|\]$/g, "").replace(/['"]/g, "");
    }
    return text
      .split(",")
      .map((x) => x.trim())
      .filter(Boolean);
  }

  function makeEraLabel(eras, rawItem) {
    if (rawItem && rawItem.era_label) return String(rawItem.era_label);
    if (rawItem && rawItem.eraLabel) return String(rawItem.eraLabel);
    if (!eras.length) return "";
    if (eras.length === 1) return eras[0];
    return eras[0] + " \u2013 " + eras[eras.length - 1];
  }

  function normaliseProduct(p, i) {
    const eras = parseEras(p.eras || p.era);
    const pal = PALETTE[i % PALETTE.length];
    return {
      id: String(p.id),
      name: String(p.name),
      brand: String(p.brand || ""),
      price: Number(p.price),
      eras,
      taste: String(p.taste || "").toLowerCase(),
      tags: Array.isArray(p.tags) ? p.tags.map(String) : [],
      story: String(p.story || ""),
      bg: p.bg || pal[0],
      fg: p.fg || pal[1],
      eraLabel: makeEraLabel(eras, p),
    };
  }

  /* ---------- Header and footer ---------- */
  const ic = (d) =>
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    d +
    "</svg>";
  const I = {
    all: '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/>',
    nostalgia:
      '<circle cx="12" cy="12" r="4"/><path d="M8.5 8.5L4 6v4.5M15.5 15.5L20 18v-4.5"/>',
    fresh: '<path d="M5 19C5 9 11 5 19 5c0 8-4 14-14 14zM5 19l8-8"/>',
    snacks: '<path d="M8 4h8M8 20h8M9 4c0 5 6 5 6 8s-6 3-6 8"/>',
    sweets:
      '<rect x="4" y="9" width="16" height="10" rx="2"/><path d="M6 9V6h12v3"/>',
    bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    cart: '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.4a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6"/>',
  };
  const tabs = [
    ["all", "All", "/index.html"],
    ["nostalgia", "Nostalgia", "/nostalgia.html"],
    ["fresh", "Fresh", "#"],
    ["snacks", "Snacks", "#"],
    ["sweets", "Sweets", "#"],
  ];
  const page = document.body.getAttribute("data-page");
  if ($("#top")) {
    $("#top").innerHTML =
      '<header class="top"><div class="top-row wrap"><a class="logo" href="/index.html">snack stop</a>' +
      '<div class="deliver">' +
      ic(I.bolt) +
      "<div><b>Delivery in 10 mins</b><small>Home \u00b7 Indiranagar, Bengaluru</small></div></div>" +
      '<label class="search">' +
      ic(I.search) +
      '<input id="search" type="search" placeholder="Search for imli candy" aria-label="Search snacks"></label>' +
      '<a class="login" href="#" id="login-btn">Login</a>' +
      '<a class="cart" href="#" aria-label="Cart">' +
      ic(I.cart) +
      '<span class="cart-text">Cart</span><span class="badge" data-cart-count hidden>0</span></a>' +
      '</div><nav class="tabs wrap" aria-label="Categories">' +
      tabs
        .map(
          (t) =>
            '<a href="' +
            t[2] +
            '"' +
            (t[0] === page ? ' class="on" aria-current="page"' : "") +
            ">" +
            ic(I[t[0]]) +
            "<span>" +
            t[1] +
            "</span></a>",
        )
        .join("") +
      "</nav></header>";
  }
  if ($("#foot"))
    $("#foot").innerHTML =
      '<footer class="foot"><div class="wrap"><b>snack stop</b> \u00b7 A little joy, on the way.</div></footer>';

  /* ---------- Auth state & Login/Register modal ---------- */
  let currentUser = null;
  const authDlg = el("dialog", { class: "cartdlg", "aria-label": "Account" });
  document.body.append(authDlg);
  authDlg.addEventListener("click", (e) => {
    if (e.target === authDlg) authDlg.close();
  });

  function updateAuthUI() {
    const btn = $("#login-btn");
    if (!btn) return;
    btn.textContent = currentUser ? currentUser + " (Logout)" : "Login";
  }

  async function refreshAuth() {
    try {
      const r = await fetch("/api/me");
      const data = await r.json();
      currentUser = data.authenticated ? data.username : null;
      updateAuthUI();
    } catch (e) {}
  }

  function suggestUsername(rawName) {
    const clean =
      (rawName || "user")
        .toLowerCase()
        .replace(/[^a-z0-9_]/g, "")
        .slice(0, 20) || "user";
    const num = Math.floor(100 + Math.random() * 900);
    return `${clean}_${num}`;
  }

  function openAuthModal(mode = "login", prefillUsername = "") {
    const isReg = mode === "register";
    const errEl = el("p", {
      style: "color:#b91c1c;font-size:14px;margin:8px 0;",
    });
    const suggestionBox = el("div", {
      style:
        "display:none;margin:8px 0;padding:10px;background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px;font-size:13px;",
    });

    const userInp = el("input", {
      type: "text",
      value: prefillUsername,
      placeholder: isReg ? "Choose a username (min 3 chars)" : "Username",
      required: "true",
      style:
        "width:100%;padding:10px;margin:6px 0;border:1px solid #d1d5db;border-radius:8px;box-sizing:border-box;",
    });
    const passInp = el("input", {
      type: "password",
      placeholder: isReg ? "Create a password (min 6 chars)" : "Password",
      required: "true",
      style:
        "width:100%;padding:10px;margin:6px 0;border:1px solid #d1d5db;border-radius:8px;box-sizing:border-box;",
    });
    const submitBtn = el(
      "button",
      {
        type: "submit",
        style:
          "width:100%;padding:10px;margin-top:8px;background:#0f766e;color:#fff;border:none;border-radius:8px;font-weight:600;cursor:pointer;",
      },
      isReg ? "Create Account" : "Sign In",
    );
    const switchBtn = el(
      "button",
      {
        type: "button",
        style:
          "background:none;border:none;color:#0f766e;text-decoration:underline;cursor:pointer;margin-top:10px;font-size:14px;",
      },
      isReg
        ? "Already have an account? Sign In"
        : "New here? Create an account",
    );
    switchBtn.addEventListener("click", () =>
      openAuthModal(isReg ? "login" : "register", userInp.value.trim()),
    );

    const form = el(
      "form",
      {},
      userInp,
      passInp,
      errEl,
      suggestionBox,
      submitBtn,
      switchBtn,
    );

    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      errEl.textContent = "";
      suggestionBox.style.display = "none";
      suggestionBox.replaceChildren();

      const username = userInp.value.trim();
      const password = passInp.value;

      if (isReg && password.length < 6) {
        errEl.textContent = "Password must be at least 6 characters.";
        return;
      }

      const endpoint = isReg ? "/api/register" : "/api/login";
      try {
        const res = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password }),
        });
        const body = await res.json();
        if (!res.ok) {
          errEl.textContent = body.error || "Authentication failed";
          if (isReg && res.status === 409) {
            const altName = suggestUsername(username);
            const useAltBtn = el(
              "button",
              {
                type: "button",
                style:
                  "margin-right:8px;padding:6px 10px;background:#0f766e;color:#fff;border:none;border-radius:6px;cursor:pointer;font-size:12px;",
              },
              `Use "${altName}"`,
            );
            useAltBtn.addEventListener("click", () => {
              userInp.value = altName;
              errEl.textContent = "";
              suggestionBox.style.display = "none";
            });

            const signInInsteadBtn = el(
              "button",
              {
                type: "button",
                style:
                  "padding:6px 10px;background:#e2e8f0;color:#0f172a;border:none;border-radius:6px;cursor:pointer;font-size:12px;",
              },
              "Sign in with this username",
            );
            signInInsteadBtn.addEventListener("click", () => {
              openAuthModal("login", username);
            });

            suggestionBox.append(
              el(
                "p",
                { style: "margin:0 0 8px 0;color:#334155;" },
                `"${username}" is already taken. Try a unique username or sign in:`,
              ),
              useAltBtn,
              signInInsteadBtn,
            );
            suggestionBox.style.display = "block";
          }
          return;
        }
        currentUser = body.username;
        updateAuthUI();
        authDlg.close();
      } catch (err) {
        errEl.textContent = "Network error while signing in.";
      }
    });

    authDlg.replaceChildren(
      el(
        "div",
        { class: "cd-head" },
        el("h2", {}, isReg ? "Create Account" : "Login"),
        el(
          "button",
          {
            class: "cd-x",
            type: "button",
            "data-auth-close": "",
            "aria-label": "Close",
          },
          "\u00d7",
        ),
      ),
      el("div", { style: "padding:16px;" }, form),
    );
    authDlg.showModal();
  }

  /* ---------- Cart & Order placement ---------- */
  const KEY = "ss-cart-v3";
  let catalog = [];
  let P = [];
  let cart = {};
  const f = { era: "", taste: "", tags: new Set(), q: "" };
  const byId = (id) =>
    catalog.find((p) => p.id === id) || P.find((p) => p.id === id);
  const save = () => {
    try {
      localStorage.setItem(KEY, JSON.stringify(cart));
    } catch (e) {}
  };

  function loadCart() {
    cart = {};
    try {
      const r = JSON.parse(localStorage.getItem(KEY));
      if (r && typeof r === "object") {
        for (const id in r) {
          const n = Math.floor(Number(r[id]));
          if (byId(id) && n > 0) cart[id] = Math.min(n, 99);
        }
      }
    } catch (e) {}
  }

  function setQty(id, q) {
    if (!byId(id)) return;
    q = Math.floor(Number(q));
    if (q > 0) cart[id] = Math.min(q, 99);
    else delete cart[id];
    save();
    $$("[data-ctrl]")
      .filter((c) => c.dataset.ctrl === id)
      .forEach((c) => c.replaceChildren(ctrl(byId(id))));
    totals();
    if (dlg.open) renderCart();
  }

  function totals() {
    let n = 0,
      t = 0;
    for (const id in cart) {
      const item = byId(id);
      if (!item) continue;
      n += cart[id];
      t += cart[id] * item.price;
    }
    $$("[data-cart-count]").forEach((e) => {
      e.textContent = n;
      e.hidden = !n;
    });
    if ($("#cartbar")) {
      $("#cartbar").hidden = !n;
      if ($("#bar-total")) {
        $("#bar-total").textContent =
          n + (n === 1 ? " item" : " items") + " | " + rs(t);
      }
    }
  }

  const mk = (id, d, text, label) =>
    el(
      "button",
      { type: "button", "data-id": id, "data-d": d, "aria-label": label },
      text,
    );

  function ctrl(p) {
    const q = cart[p.id];
    if (!q) {
      const b = mk(p.id, "1", "+", "Add " + p.name);
      b.className = "plus";
      return b;
    }
    return el(
      "div",
      { class: "step" },
      mk(p.id, "-1", "\u2212", "Remove one"),
      el("span", {}, String(q)),
      mk(p.id, "1", "+", "Add one"),
    );
  }

  function card(p) {
    const badges = el("div", { class: "badges" });
    if (p.eraLabel)
      badges.append(el("span", { class: "badge-pill era", text: p.eraLabel }));
    if (p.taste)
      badges.append(
        el("span", { class: "badge-pill taste", text: cap(p.taste) }),
      );

    const c = el(
      "article",
      { class: "card", "data-id": p.id },
      el(
        "div",
        { class: "art" },
        el("span", { class: "eta" }, "10 mins"),
        el("b", { class: "num" }, String(P.indexOf(p) + 1).padStart(2, "0")),
        el("span", { class: "lab" }, "Little joys"),
        el("div", { class: "ctrl", "data-ctrl": p.id }, ctrl(p)),
      ),
      el("h3", {}, p.name),
      el("p", { class: "brand" }, p.brand),
      badges,
      el("p", { class: "price" }, rs(p.price)),
      el(
        "div",
        { class: "tags" },
        ...p.tags.slice(0, 2).map((t) => el("span", { class: "tag" }, cap(t))),
      ),
      el("p", { class: "story" }, p.story),
    );
    c.style.setProperty("--bg", colour(p.bg, "#FFE3BF"));
    c.style.setProperty("--fg", colour(p.fg, "#2B2118"));
    return c;
  }

  const none = () =>
    el(
      "p",
      { class: "empty" },
      "Nothing found. Try fewer filters or a different word. ",
      el(
        "button",
        { class: "chip", type: "button", "data-reset": "" },
        "Clear filters",
      ),
    );

  function draw() {
    const words = f.q.toLowerCase().split(/\s+/).filter(Boolean);
    const list = P.filter(
      (p) =>
        (!f.era || p.eras.includes(f.era)) &&
        (!f.taste || p.taste === f.taste) &&
        (!f.tags.size || p.tags.some((t) => f.tags.has(t))) &&
        words.every((w) =>
          (p.name + " " + p.brand + " " + p.taste + " " + p.tags.join(" "))
            .toLowerCase()
            .includes(w),
        ),
    );
    $$("[data-products]").forEach((box) =>
      box.replaceChildren(...(list.length ? list.map(card) : [none()])),
    );
    $$("[data-count]").forEach((c) => {
      c.textContent = list.length + (list.length === 1 ? " item" : " items");
    });
  }

  function syncChips() {
    $$("[data-era]").forEach((c) =>
      c.classList.toggle("on", c.dataset.era === (f.era || "all")),
    );
    $$("[data-taste]").forEach((c) =>
      c.classList.toggle("on", c.dataset.taste === (f.taste || "all")),
    );
    $$("[data-tag]").forEach((c) =>
      c.classList.toggle("on", f.tags.has(c.dataset.tag)),
    );
  }

  const dlg = el("dialog", { class: "cartdlg", "aria-label": "Your cart" });
  document.body.append(dlg);
  dlg.addEventListener("click", (e) => {
    if (e.target === dlg) dlg.close();
  });

  async function checkoutCart(statusMsgEl) {
    if (!currentUser) {
      dlg.close();
      openAuthModal("login");
      return;
    }
    const ids = Object.keys(cart).filter((id) => byId(id));
    if (!ids.length) return;
    statusMsgEl.textContent = "Placing order...";
    try {
      for (const id of ids) {
        const addRes = await fetch("/api/cart", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ product_id: id, quantity: cart[id] }),
        });
        if (!addRes.ok) {
          const err = await addRes.json();
          statusMsgEl.textContent = err.error || "Failed to sync cart item";
          return;
        }
      }
      const orderRes = await fetch("/api/orders", { method: "POST" });
      const orderData = await orderRes.json();
      if (!orderRes.ok) {
        statusMsgEl.textContent = orderData.error || "Failed to place order";
        return;
      }
      cart = {};
      save();
      $$("[data-ctrl]").forEach((c) => {
        const prod = byId(c.dataset.ctrl);
        if (prod) c.replaceChildren(ctrl(prod));
      });
      totals();
      dlg.replaceChildren(
        el(
          "div",
          { class: "cd-head" },
          el("h2", {}, "Order Placed!"),
          el(
            "button",
            {
              class: "cd-x",
              type: "button",
              "data-close": "",
              "aria-label": "Close",
            },
            "\u00d7",
          ),
        ),
        el(
          "div",
          { style: "padding:16px;" },
          el(
            "p",
            {},
            "Order #" +
              orderData.order_id +
              " (" +
              orderData.status +
              ") - Total: " +
              rs(orderData.total_amount),
          ),
          el(
            "a",
            {
              href: "/orders/" + orderData.order_id + "/track",
              style:
                "display:inline-block;margin-top:12px;padding:10px 16px;background:#0f766e;color:#fff;border-radius:8px;text-decoration:none;font-weight:600;",
            },
            "Track Order #" + orderData.order_id + " \u2192",
          ),
        ),
      );
    } catch (e) {
      statusMsgEl.textContent = "Network error placing order.";
    }
  }

  function renderCart() {
    const ids = Object.keys(cart).filter((id) => byId(id));
    let total = 0;
    const rows = ids.map((id) => {
      const p = byId(id),
        q = cart[id];
      total += p.price * q;
      return el(
        "li",
        { class: "cd-row" },
        el(
          "div",
          {},
          el("b", {}, p.name),
          el("small", {}, rs(p.price) + " each"),
        ),
        el(
          "div",
          { class: "step" },
          mk(id, "-1", "\u2212", "Remove one"),
          el("span", {}, String(q)),
          mk(id, "1", "+", "Add one"),
        ),
        el("b", { class: "cd-line" }, rs(p.price * q)),
        el(
          "button",
          {
            class: "cd-rm",
            type: "button",
            "data-rm": id,
            "aria-label": "Remove " + p.name,
          },
          "\u00d7",
        ),
      );
    });

    const statusMsg = el("p", {
      style: "color:#b91c1c;font-size:14px;padding:0 16px;",
    });
    const orderBtn = el(
      "button",
      {
        type: "button",
        style:
          "width:calc(100% - 32px);margin:12px 16px 16px;padding:12px;background:#0f766e;color:#fff;border:none;border-radius:8px;font-weight:600;cursor:pointer;",
      },
      currentUser ? "Place Order" : "Login to Place Order",
    );
    orderBtn.addEventListener("click", () => checkoutCart(statusMsg));

    dlg.replaceChildren(
      el(
        "div",
        { class: "cd-head" },
        el("h2", {}, "Your cart"),
        el(
          "button",
          {
            class: "cd-x",
            type: "button",
            "data-close": "",
            "aria-label": "Close cart",
          },
          "\u00d7",
        ),
      ),
      ids.length
        ? el("ul", { class: "cd-list" }, ...rows)
        : el(
            "p",
            { class: "cd-empty" },
            "Your cart is empty. Add a little joy.",
          ),
      ids.length
        ? el(
            "div",
            { class: "cd-total" },
            el("span", {}, "Total"),
            el("b", {}, rs(total)),
          )
        : el("span"),
      ids.length ? statusMsg : el("span"),
      ids.length ? orderBtn : el("span"),
    );
  }

  const box = $("#search");
  if (box)
    box.addEventListener("input", () => {
      f.q = box.value;
      draw();
    });

  document.addEventListener("click", async (e) => {
    const loginTrigger = e.target.closest("#login-btn, .login");
    if (loginTrigger) {
      e.preventDefault();
      if (currentUser) {
        await fetch("/api/logout", { method: "POST" });
        currentUser = null;
        updateAuthUI();
      } else {
        openAuthModal("login");
      }
      return;
    }
    if (e.target.closest("[data-auth-close]")) {
      authDlg.close();
      return;
    }
    if (!P.length && !catalog.length) return;
    const open = e.target.closest(".cart,#cartbar");
    if (open) {
      e.preventDefault();
      renderCart();
      dlg.showModal();
      return;
    }
    if (e.target.closest("[data-close]")) {
      dlg.close();
      return;
    }
    const s = e.target.closest("[data-d]");
    if (s) {
      setQty(s.dataset.id, (cart[s.dataset.id] || 0) + Number(s.dataset.d));
      return;
    }
    const r = e.target.closest("[data-rm]");
    if (r) {
      setQty(r.dataset.rm, 0);
      return;
    }
    const c = e.target.closest(
      "[data-era],[data-taste],[data-tag],[data-reset]",
    );
    if (!c) return;
    const d = c.dataset;
    if ("reset" in d) {
      f.era = f.taste = f.q = "";
      f.tags.clear();
      if (box) box.value = "";
    } else if (d.tag != null) {
      f.tags.has(d.tag) ? f.tags.delete(d.tag) : f.tags.add(d.tag);
    } else {
      const k = d.era != null ? "era" : "taste";
      f[k] = d[k] === "all" || f[k] === d[k] ? "" : d[k];
    }
    syncChips();
    draw();
  });

  window.SS = {
    applyAvailability: function (pincode, storeName, products) {
      const list = Array.isArray(products)
        ? products.map(normaliseProduct)
        : [];
      P = list;
      draw();
      totals();
    },
    clearAvailability: function () {
      P = catalog.slice();
      draw();
      totals();
    },
    toast: function (msg) {
      const statusEl = document.getElementById("pincode-status");
      if (statusEl && msg) {
        statusEl.setAttribute("data-toast", msg);
      }
    },
  };

  const fail = () =>
    $$("[data-products]").forEach((b) =>
      b.replaceChildren(
        el(
          "p",
          { class: "empty" },
          "Couldn't load products from /api/products. Make sure the Flask app is running and the database is seeded.",
        ),
      ),
    );

  refreshAuth();

  fetch("/api/products", { headers: { Accept: "application/json" } })
    .then((r) => {
      if (!r.ok) throw new Error("bad response");
      return r.json();
    })
    .then((d) => {
      catalog = (Array.isArray(d) ? d : [])
        .filter(
          (p) =>
            p &&
            (typeof p.id === "string" || Number.isFinite(p.id)) &&
            typeof p.name === "string" &&
            Number.isFinite(Number(p.price)),
        )
        .map(normaliseProduct);
      P = catalog.slice();
      if (!P.length) throw new Error("no products");
      loadCart();
      if ($("#tagchips")) {
        const all = P.flatMap((p) => p.tags);
        const shared = [...new Set(all)].filter(
          (t) => all.filter((x) => x === t).length > 1,
        );
        $("#tagchips").replaceChildren(
          ...shared.map((t) =>
            el(
              "button",
              { class: "chip", type: "button", "data-tag": t },
              cap(t),
            ),
          ),
        );
      }
      syncChips();
      draw();
      totals();
    })
    .catch(fail);
})();
