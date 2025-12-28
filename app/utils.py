import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
PRODUCTS_FILE = DATA_DIR / "products.json"
CARTS_FILE = DATA_DIR / "carts.json"


def load_products():
    path = PRODUCTS_FILE
    if not path.exists():
        return []
    with open(path, "r") as f:
        return json.load(f)


def load_carts():
    path = CARTS_FILE
    if not path.exists():
        return {}
    with open(path, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def save_carts(carts):
    with open(CARTS_FILE, "w") as f:
        json.dump(carts, f, indent=2)


def get_categories():
    products = load_products()
    return list(set(p["category"] for p in products))


def is_category(text: str):
    categories = get_categories()
    return text.lower() in [c.lower() for c in categories]


def get_products_by_category(category):
    products = load_products()
    return [p for p in products if p["category"].lower() == category.lower()]


    return [p for p in products if p["category"].lower() == category.lower()]


def get_product_by_name(name):
    products = load_products()
    name_clean = name.strip().lower()
    
    # 1. Exact match
    match = next((p for p in products if p["name"].lower() == name_clean), None)
    if match: return match
    
    # 2. Truncated match (WhatsApp Lists max title length is 24)
    if len(name) >= 23:
         # Find product that starts with this name
         match = next((p for p in products if p["name"].lower().startswith(name_clean)), None)
         return match
         
    return None


def search_products(query):
    products = load_products()
    query = query.lower()
    return [p for p in products if query in p["name"].lower()]


def add_to_cart(phone, product_id):
    carts = load_carts()
    products = load_products()
    
    product = next((p for p in products if p["id"] == product_id), None)
    if not product:
        return False

    if phone not in carts:
        carts[phone] = {"items": [], "total": 0}

    # Check if item already in cart
    item_in_cart = next((i for i in carts[phone]["items"] if i["id"] == product_id), None)
    if item_in_cart:
        item_in_cart["quantity"] += 1
        item_in_cart["subtotal"] = item_in_cart["quantity"] * product["price"]
    else:
        carts[phone]["items"].append({
            "id": product["id"],
            "name": product["name"],
            "price": product["price"],
            "quantity": 1,
            "subtotal": product["price"]
        })
    
    # Recalculate total
    carts[phone]["total"] = sum(i["subtotal"] for i in carts[phone]["items"])
    save_carts(carts)
    return True


def get_cart(phone):
    carts = load_carts()
    return carts.get(phone, {"items": [], "total": 0})


def remove_from_cart(phone, product_id):
    carts = load_carts()
    if phone not in carts:
        return False

    cart = carts[phone]
    # Filter out the item to remove
    initial_count = len(cart["items"])
    cart["items"] = [item for item in cart["items"] if item["id"] != product_id]
    
    if len(cart["items"]) == initial_count:
        return False # Item not found

    # Recalculate total
    cart["total"] = sum(i["subtotal"] for i in cart["items"])
    save_carts(carts)
    return True


def clear_cart(phone):
    carts = load_carts()
    if phone in carts:
        carts[phone] = {"items": [], "total": 0}
        save_carts(carts)
        return True
    return False
