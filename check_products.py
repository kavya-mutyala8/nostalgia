import json 
import os

try:
    if not os.path.exists("products.json"):
        print("Friendly message: products.json file does not exist.")
        exit()
    with open("products.json", "r", encoding="utf-8") as f:
        cards = json.load(f)
except json.JSONDecodeError as e:
    print(f"Friendly JSON error with line number: {e}")
    exit()
except Exception as e:
    print(f"Friendly message: Error loading products.json: {e}")
    exit()

if not isinstance(cards, list):
    print("error: products.json must contain a list of cards at the top level.")
    exit()

problems = []
seen_ids = set()

valid_tastes = {"sweet", "salty", "sour", "spicy"}
required_fields = {"id", "name", "brand", "price", "era", "taste", "tags", "story"}

for index, card in enumerate(cards):
    card_num = index + 1

    if not isinstance(card, dict):
        problems.append(f"card {card_num}: card must be a dictionary")
        continue

    for fields in required_fields:
        if fields not in card:
            problems.append(f"card {card_num}: missing field '{fields}'")

    if "price" in card:
        price = card["price"]
        if not isinstance(price, (int, float)) or isinstance(price, bool) or price <= 0:
            problems.append(f"card {card_num}: price must be a positive number")

    if "era" in card:
        era = card["era"]
        if not isinstance(era, list) or len(era) == 0:
            problems.append(f"card {card_num}: era must be a list")
        else:
            for item in era:
                if not isinstance(item, str):
                    problems.append(f"card {card_num}: era items must be text")
                    break

    if "tags" in card:
        tags = card["tags"]
        if not isinstance(tags, list):
            problems.append(f"card {card_num}: tags must be a list")
        else:
            for tag in tags:
                if not isinstance(tag, str):
                    problems.append(f"card {card_num}: tags must contain only text")
                    break

    if "taste" in card:
        taste = card["taste"]
        if not isinstance(taste, str) or taste not in valid_tastes:
            problems.append(f"card {card_num}: taste must be one of sweet, salty, sour, spicy")

    if "story" in card:
        story = card["story"]
        if not isinstance(story, str) or not story.strip():
            problems.append(f"card {card_num}: story must not be empty")

    if "id" in card:
        card_id = card["id"]
        if not isinstance(card_id, int) or isinstance(card_id, bool):
            problems.append(f"card {card_num}: id must be a whole number")
        else:
            if card_id in seen_ids:
                problems.append(f"card {card_num}: duplicate id {card_id}")
            else:
                seen_ids.add(card_id)

    if "name" in card:
        name = card["name"]
        if not isinstance(name, str) or not name.strip():
            problems.append(f"card {card_num}: name must be non-empty text")

    if "brand" in card:
        brand = card["brand"]
        if not isinstance(brand, str) or not brand.strip():
            problems.append(f"card {card_num}: brand must be non-empty text")

print(len(cards))

if not problems:
    print("all good")
else:
    for prob in problems:
        print(prob)