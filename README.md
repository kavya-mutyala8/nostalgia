# Nostalgia

A quick-commerce section for childhood snacks sold in India. You can browse 10 snacks, search and filter them, read a short story about each one, add them to a server-side cart, track orders, and check simulated dark-store pincode availability. It is a portfolio project that I built stage by stage to learn full-stack development and web security.

> **Not affiliated with Swiggy, Blinkit, Zepto or any other company.** Stores, stock and availability in this project are simulated.

## The idea

Quick-commerce apps are great for groceries, but they have no place for the snacks many of us grew up with. Nostalgia adds a "Nostalgia" section to a q-commerce app. You tap it in the navbar, see snacks by era and taste, check delivery availability by 6-digit pincode, and place tracked orders.

## Status

**Front end & Backend (v1): done.**

| Stage | What                                               | Status  |
| ----- | -------------------------------------------------- | ------- |
| N1    | Snack research, `products.json` and a data checker | ✅ Done |
| N2    | Static pages: home, nostalgia, responsive grid     | ✅ Done |
| N3    | JavaScript: filters, search, cart                  | ✅ Done |
| N4    | Flask backend and SQLite                           | ✅ Done |
| N5    | Accounts, server-side cart, orders                 | ✅ Done |
| N6    | Order tracking page                                | ✅ Done |
| N7    | Security pass and threat model                     | ✅ Done |
| N8    | Simulated pincode availability                     | ✅ Done |
| N9    | Polish, demo and write-up                          | ✅ Done |

## What works now

- **Data:** 10 snacks in `products.json`. Each has an id, name, brand, price, era, taste, tags and a short story written in my own words from my own memory.
- **Data checker:** `check_products.py` loads the file and checks that all 8 fields exist, that the price is a positive number, that tags is a list, that the story is not empty and that no id is repeated. It collects every problem and prints them together, naming the card and the field. I tested it by breaking the data on purpose (missing field, price as text, negative price, empty story, duplicate id, a missing comma).
- **Pages:** Home, Nostalgia, and protected Order Tracking (`track.html`), with a shared navbar and a responsive grid that works on phone-width windows with no sideways scrolling.
- **Flask API & SQLite:** `database.py` and `app.py` serve products with parameterized search and filters (`q`, `era`, `taste`), user registration/login, persistent server-side cart, and user-isolated orders.
- **Simulated Pincode Availability:** Separate `stores`, `store_pincodes`, and `inventory` tables for Mumbai (`400001`, `400050`), Delhi (`110001`, `110016`), and Vijayawada (`520001`, `520010`) with strict 6-digit numeric validation.
- **Safe text:** Story text is shown with `textContent` and Jinja2 auto-escaping, so HTML such as `<b>test</b>` is displayed as plain text and never runs as code.

## Run it

1. Clone this repo and activate a virtual environment:

   python -m venv venv
   venv\Scripts\activate

2. Install dependencies:

   pip install -r requirements.txt

3. Validate `products.json` and seed `nostalgia.db`:

   python check_products.py
   python database.py

4. Start the Flask server and open `http://127.0.0.1:5000`:

   python app.py

5. Run all automated tests:

   python -m pytest

## About the data

- **Snack selection:** I started from a shortlist of 12 and kept 10, with at least 3 decades, and a mix of sweet, salty, sour and spicy.
- **Price rule:** one rule for all snacks: the smallest pack I could see in a quick-commerce app at the reference pincode (Mumbai 400001) on the date written in `DATA_NOTES.md`. Prices are snapshots and may be out of date.
- **Pincodes checked:** Mumbai 400001, where fewer snacks were available.
- **Stories:** written by me from my own and my family's memories. I don't state brand history as fact unless I checked it.
- **Images:** the project doesn't include product photos, because I don't own them.
- **Research:** snack leads came from Genspark.ai and were then checked by hand in the apps. The leads alone were not treated as proof.

## Security notes

I'm treating security as part of the project, not an afterthought.

- Story text is shown as plain text (`textContent` and Jinja2 auto-escaping), so it can't run as code (XSS).
- No secrets are stored in Git, and `.env` and `*.db` are ignored in `.gitignore`.
- Stage N7 covers IDOR (user A must not read user B's order), SQL injection on every input, password hashing, login attempt limits and input validation. Full attack tests and results are documented in `THREAT_MODEL.md`.
- Because this is a simulated project, the server always uses its own prices at checkout and never the price sent by the browser (stage N5).

## Simulated parts & current limits (v1)

- **Dark-store stock & pincodes:** Store locations and stock counts for Mumbai, Delhi, and Vijayawada are simulated in SQLite for demonstration purposes.
- **Checkout & payment:** Orders start in `placed` status without a live payment gateway.
- **Login rate limiting:** Failed-attempt counters are stored in memory and reset when the Flask server restarts.

## Roadmap

- [x] **N4 Flask and SQLite:** a products table (catalogue only, no stock), a seed script that loads `products.json`, routes to list, get and filter products, parameterized queries only, and pytest tests for every route.
- [x] **N5 Accounts and orders:** register and login with hashed passwords, safe session cookies, a cart saved on the server, orders with status "placed", and an order history that shows only my own orders.
- [x] **N6 Order tracking:** Placed → Packed → Out for delivery → Delivered, read from the database.
- [x] **N7 Security pass:** IDOR, SQLi, XSS, login rate limiting, input validation, and `THREAT_MODEL.md`.
- [x] **N8 Pincode availability (simulated):** fake dark stores for Mumbai, Delhi and Vijayawada with different stock. Enter a pincode (exactly 6 digits) and the grid updates, or shows "We don't deliver here yet." Catalogue and inventory stay in separate tables.
- [x] **N9 Finish:** design polish, automated tests, and final write-up.
- [ ] **Connect to webhook-inbox:** payment, warehouse and rider events arrive as signed webhook events. [webhook-inbox](https://github.com/kavya-mutyala8/webhook-inbox) verifies them and the order status in Nostalgia updates.

## What I learned so far

- A data checker that reports all problems at once is much more useful than one that stops at the first error.
- Showing user-written text with `textContent` instead of `innerHTML` is a simple habit that prevents a whole class of attacks.
- Catalogue data and stock data should be kept separate, because prices and descriptions rarely change while availability changes all the time.
- Writing the test cases first, such as empty search, negative quantity and very long text, found problems before the pages did.

## Credits and honesty

- I write the code for this project myself. I use AI assistants to explain concepts and to plan the stages, and I use official documentation while I learn. I note where I got help.
- Snack research leads: Genspark.ai.

## Author

**Kavya Mutyala** · India
[GitHub](https://github.com/kavya-mutyala8) · [LinkedIn](https://www.linkedin.com/in/kavya-mutyala)
