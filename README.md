# Nostalgia

A quick-commerce section for childhood snacks sold in India. You can browse 10 snacks, search and filter them, read a short story about each one, and add them to a cart. It is a portfolio project that I'm building stage by stage to learn full-stack development and web security.

> **Not affiliated with Swiggy, Blinkit, Zepto or any other company.** Stores, stock and availability in this project are simulated.

## The idea

Quick-commerce apps are great for groceries, but they have no place for the snacks many of us grew up with. Nostalgia adds a "Nostalgia" section to a q-commerce app. You tap it in the navbar, see snacks by era and taste, and add them to your cart. Later, you will type a pincode and see what is available at the nearest dark store.

## Status

**Front end: done. Backend: in progress.**

| Stage | What                                               | Status     |
| ----- | -------------------------------------------------- | ---------- |
| N1    | Snack research, `products.json` and a data checker | ✅ Done    |
| N2    | Static pages: home, nostalgia, responsive grid     | ✅ Done    |
| N3    | JavaScript: filters, search, cart                  | ✅ Done    |
| N4    | Flask backend and SQLite                           | 🔨 Next    |
| N5    | Accounts, server-side cart, orders                 | ⬜ Planned |
| N6    | Order tracking page                                | ⬜ Planned |
| N7    | Security pass and threat model                     | ⬜ Planned |
| N8    | Simulated pincode availability                     | ⬜ Planned |
| N9    | Polish, demo and write-up                          | ⬜ Planned |

## What works now

- **Data:** 10 snacks in `products.json`. Each has an id, name, brand, price, era, taste, tags and a short story written in my own words from my own memory.
- **Data checker:** `check_products.py` loads the file and checks that all 8 fields exist, that the price is a positive number, that tags is a list, that the story is not empty and that no id is repeated. It collects every problem and prints them together, naming the card and the field. I tested it by breaking the data on purpose (missing field, price as text, negative price, empty story, duplicate id, a missing comma).
- **Pages:** Home and Nostalgia, with a shared navbar and a responsive grid that works on phone-width windows with no sideways scrolling.
- **JavaScript cards:** the snack cards are built from `products.json` instead of copied HTML.
- **Filters:** by era, taste and tags, and they can be combined.
- **Search:** by name and tags, ignoring capital letters and extra spaces, with a "nothing found" message.
- **Cart (in the browser):** add, remove, change quantity and see the total.
- **Safe text:** story text is shown with `textContent`, not `innerHTML`, so HTML such as `<b>test</b>` is displayed as plain text and never runs as code.

## Run it

1. Clone this repo.
2. Open the folder in VS Code and start **Live Server** on `index.html`. Double-clicking `index.html` also works.
3. To check the data, run:
   ```
   python check_products.py
   ```

## Project structure

```
nostalgia/
├── index.html          Home page
├── nostalgia.html      Nostalgia section page
├── products.json       The 10 snack cards
├── check_products.py   Validates products.json
├── static/
│   ├── app.js          Cards, filters, search, cart
│   └── style.css       Styling
├── DATA_NOTES.md       How the data was collected
├── FUTURE_IDEAS.md     Ideas for later stages
├── MEMORY_WISHLIST.md  Snacks I remember but left out of v1
└── SECURITY_NOTES.md   Security issues to handle in later stages
```

## About the data

- **Snack selection:** I started from a shortlist of 12 and kept 10, with at least 3 decades, and a mix of sweet, salty, sour and spicy.
- **Price rule:** one rule for all snacks: the smallest pack I could see in a quick-commerce app at the reference pincode (Mumbai 400001) on the date written in `DATA_NOTES.md`. Prices are snapshots and may be out of date.
- **Pincodes checked:** Mumbai 400001, where fewer snacks were available.
- **Stories:** written by me from my own and my family's memories. I don't state brand history as fact unless I checked it.
- **Images:** the project doesn't include product photos, because I don't own them.
- **Research:** snack leads came from Genspark.ai and were then checked by hand in the apps. The leads alone were not treated as proof.

## Security notes

I'm treating security as part of the project, not an afterthought.

- Story text is shown as plain text, so it can't run as code (XSS).
- No secrets are stored in Git, and `.env` is ignored.
- Stage N7 covers IDOR (user A must not read user B's order), SQL injection on every input, password hashing, login attempt limits and input validation. It ends with a `THREAT_MODEL.md` with attack tests and results.
- Because this is a simulated project, the server will always use its own prices at checkout and never the price sent by the browser (stage N5).

## Roadmap

- [ ] **N4 Flask and SQLite:** a products table (catalogue only, no stock), a seed script that loads `products.json`, routes to list, get and filter products, parameterized queries only, and pytest tests for every route.
- [ ] **N5 Accounts and orders:** register and login with hashed passwords, safe session cookies, a cart saved on the server, orders with status "placed", and an order history that shows only my own orders.
- [ ] **N6 Order tracking:** Placed → Packed → Out for delivery → Delivered, read from the database.
- [ ] **N7 Security pass:** see above.
- [ ] **N8 Pincode availability (simulated):** fake dark stores for Mumbai, Delhi and Vijayawada with different stock. Enter a pincode (exactly 6 digits) and the grid updates, or shows "We don't deliver here yet." Catalogue and inventory stay in separate tables.
- [ ] **N9 Finish:** design polish, a demo, a short demo video and a final write-up.
- [ ] **Connect to webhook-inbox:** payment, warehouse and rider events arrive as signed webhook events. [webhook-inbox](https://github.com/kavya-mutyala8/webhook-inbox) verifies them and the order status in Nostalgia updates. Planned once webhook-inbox v1 and stages N1 to N6 are finished.

## What I learned so far

- A data checker that reports all problems at once is much more useful than one that stops at the first error.
- Showing user-written text with `textContent` instead of `innerHTML` is a simple habit that prevents a whole class of attacks.
- Catalogue data and stock data should be kept separate, because prices and descriptions rarely change while availability changes all the time.
- Writing the test cases first, such as empty search, negative quantity and very long text, found problems before the pages did.

## Credits and honesty

- I write the code for this project myself. I use AI assistants to explain concepts and to plan the stages, and I use official documentation while I learn. I note where I got help.
- Snack research leads: Genspark.ai.

## Author

**Kavya Mutyala** · Vijayawada, India
[GitHub](https://github.com/kavya-mutyala8) · [LinkedIn](https://www.linkedin.com/in/kavya-mutyala)
