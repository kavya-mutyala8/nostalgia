# Nostalgia

A quick-commerce storefront for childhood snacks sold in India, built stage by stage to learn full-stack development and web security.

Users can browse 10 snacks, search and filter by era or taste, read a short story about each one, add them to a server-side cart, place orders, track order progress with live status polling, and check simulated dark-store pincode availability. It pairs with [webhook-inbox](https://github.com/kavya-mutyala8/webhook-inbox), which verifies signed incoming webhook events and forwards authenticated status transitions to Nostalgia.

> **Not affiliated with Swiggy, Blinkit, Zepto or any other company.** Stores, stock and availability in this project are simulated.

**Demo:** not deployed. It runs locally in about a minute (see [How to run](#how-to-run)).

**Tech stack:** Python · Flask · SQLite · Werkzeug · pytest

## The idea

Quick-commerce apps are great for groceries, but they have no place for the snacks many of us grew up with. Nostalgia adds a "Nostalgia" section to a q-commerce app: you tap it in the navbar, browse snacks by era and taste, check delivery availability by 6-digit pincode, and place tracked orders.

## Security design

| Protection                            | How it works                                                                                                                                                |
| :------------------------------------ | :---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Session & secret handling             | Requires `SECRET_KEY` from the environment (no hardcoded fallback) and sets `HttpOnly` and `SameSite=Lax` flags on session cookies.                         |
| Internal webhook auth                 | `POST /internal/order-status` requires `INTERNAL_API_SECRET` and validates `X-Internal-Secret` in constant time (`hmac.compare_digest`).                    |
| Brute-force protection                | Tracks failed login attempts and locks accounts temporarily after repeated failures (`429`).                                                                |
| Access & state control                | Enforces authentication on cart/order routes, isolates order history by user ID, and validates order state transitions in SQLite.                           |
| XSS & injection safety                | Renders story text with `textContent` and Jinja2 auto-escaping (so HTML like `<b>test</b>` stays plain text), using parameterized SQL queries throughout.   |
| Input validation & checkout integrity | Validates 6-digit numeric pincodes, product/cart inputs, and JSON payloads, while computing order totals from server-side prices rather than browser input. |

## What works today

- **Snack catalogue (`products.json`)**: 10 snacks, each with `id`, `name`, `brand`, `price`, `era`, `taste`, `tags`, and a short story written from personal memory.
- **Data checker (`check_products.py`)**: loads `products.json` and checks that all 8 required fields exist, `price` is a positive number, `tags` is a list, `story` is non-empty, and `id` values are unique—collecting every error and printing them together by card and field (tested against missing fields, string/negative prices, empty stories, duplicate IDs, and syntax errors).
- **Pages & UI**: Home (`/`, `/index.html`), Nostalgia catalogue (`/nostalgia.html`), and protected order tracking (`/orders/<id>/track` via `track.html`) with a shared navbar, `/api/products` catalog loading, formatted era badges (`parse_era` / `era_label` / `decorate_product`), 5-second live status polling, and a responsive grid that works on phone-width windows without sideways scrolling.
- **Flask API & SQLite**: `database.py` and `app.py` provide parameterized search and filtering (`q`, `era`, `taste`), user registration/login with hashed passwords, a persistent server-side cart, and user-isolated orders starting in `placed` status.
- **Simulated pincode availability**: separate `stores`, `store_pincodes`, and `inventory` tables for Mumbai (`400001`, `400050`), Delhi (`110001`, `110016`), and a third city, with strict 6-digit numeric validation.
- **Internal status endpoint (`POST /internal/order-status`)**: authenticates `X-Internal-Secret`, normalizes numeric or `ord_<id>` order IDs, validates target `status`, and applies state transitions through `apply_order_status_transition`.

## Known limits

- **Simulated dark stores & pincodes**: Store locations, pincode coverage, and stock counts for Mumbai, Delhi, and a third city are simulated in SQLite for demonstration purposes.
- **Checkout & payment**: Orders start in `placed` status without a live payment gateway.
- **Login rate limiting**: Failed-attempt counters are stored in memory and reset when the Flask server restarts.
- **Development server**: Runs on Flask's development server (`FLASK_DEBUG` off by default), suited for local verification rather than production.

## How to run

```bash
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env
```

Set `SECRET_KEY` and `INTERNAL_API_SECRET` (plus optional `PORT` and `FLASK_DEBUG`) in `.env`, then validate the snack data, seed `nostalgia.db`, and start the server (use `PORT=5001` when running alongside `webhook-inbox` on port `5000`):

```bash
python check_products.py
python database.py
set PORT=5001
python app.py
```

Open `http://127.0.0.1:5001` in your browser (or `http://127.0.0.1:5000` if running standalone on the default port).

## How to test

```bash
python -m pytest -q
```

## About the data

- **Snack selection**: narrowed from a shortlist of 12 to 10 snacks spanning at least 3 decades with a mix of sweet, salty, sour, and spicy flavours.
- **Price rule**: smallest pack size observed in a quick-commerce app at reference pincode 400001 (Mumbai) on the date recorded in `DATA_NOTES.md`; prices are snapshots and may become outdated.
- **Pincodes checked**: Mumbai 400001 (where fewer snacks were available), alongside simulated sets for Delhi and a third city.
- **Stories**: written from personal and family memories rather than stating unverified brand history as fact.
- **Images**: product photos are not included in the repository because they are not owned by the project.
- **Research**: initial snack leads came from Genspark.ai and were manually verified in-app rather than treated as proof on their own.

## Roadmap & build stages

- [x] **N1** Snack research & data checker: snack research, `products.json`, and `check_products.py`.
- [x] **N2** Static pages: home, nostalgia, and responsive grid.
- [x] **N3** (paste this line from Gemini)
- [x] **N4** (paste this line from Gemini)
- [x] **N5** Accounts and orders: registration and login with hashed passwords, safe session cookies, persistent server-side cart, placed orders, and user-scoped order history.
- [x] **N6** Order tracking: Placed → Packed → Out for delivery → Delivered read from the database.
- [x] **N7** Security pass: IDOR, SQLi, XSS, login rate limiting, input validation, and `THREAT_MODEL.md`.
- [x] **N8** Pincode availability (simulated): dark stores for Mumbai, Delhi, and a third city with distinct stock, 6-digit pincode filtering (or "We don't deliver here yet."), and catalogue/inventory kept in separate tables.
- [x] **N9** Finish: design polish, automated tests, and final write-up.
- [x] **Connect to webhook-inbox**: payment, warehouse, and rider events arrive as signed webhook events; webhook-inbox verifies them and updates order status in Nostalgia.

## What I learned

- A data checker that collects and reports every problem at once is much more useful than one that stops at the first error.
- Rendering text with `textContent` and template auto-escaping instead of `innerHTML` prevents XSS cleanly.
- Keeping catalogue data separate from stock and order tables makes sense because descriptions and prices rarely change while availability changes constantly.
- Writing edge-case tests early (empty search, negative or invalid quantities, malformed inputs, and long text) catches bugs before UI testing.

## AI help

I wrote the code myself. I used AI assistants to explain concepts, plan build stages, and draft parts of the documentation, which I reviewed and edited myself. Snack discovery leads came from Genspark.ai.

## Author

**Kavya Mutyala** · India

[GitHub](https://github.com/kavya-mutyala8) · [LinkedIn](https:/www.linkedin.com/in/kavya-mutyala)
