from fastapi import APIRouter, Request
from app.config import UPI_ID, MERCHANT_NAME
from app.gupshup import send_text, send_interactive_message
from app.utils import (
    get_categories,
    get_products_by_category,
    search_products,
    add_to_cart,
    get_cart,
    is_category,
    get_product_by_name,
    remove_from_cart,
    clear_cart
)
from urllib.parse import urlencode
import time

router = APIRouter()


@router.post("/webhook/whatsapp")
async def whatsapp_webhook(request: Request):
    data = await request.json()
    print("Incoming payload:", data)

    if data.get("type") != "message":
        return {"status": "ignored"}

    payload = data.get("payload", {})
    sender = payload.get("sender")
    message_data = payload.get("payload", {})

    if not sender or not message_data:
        return {"status": "invalid payload"}

    sender_phone = sender.get("phone")
    sender_name = sender.get("name", "Customer")
    
    # Handle Text Messages
    text = message_data.get("text", "").strip()
    
    # 0. Ignore Proxy Messages
    if text.lower().startswith("proxy"):
        return {"status": "ignored proxy message"}
    
    # Handle Interactive Responses (Buttons/Lists)
    # Gupshup/WhatsApp sometimes uses 'id', 'reply', or 'postbackText' for the payload ID
    # Fix: Prioritize 'postbackText' (specific row/button ID) over 'id' (which might be the generic list msgid)
    reply_id = message_data.get("postbackText") or message_data.get("id") or message_data.get("reply")
    reply_title = message_data.get("title")
    reply_type = payload.get("type") # text, reply_button, reply_list etc.

    print(f"DEBUG: Processed ID={reply_id}, Title={reply_title}, Type={reply_type}")

    # 1. Main Menu Command
    if text.lower() in ["hi", "hello", "start", "menu", "main menu"] or reply_id == "menu":
        send_main_menu(sender_phone, sender_name)
    
    # 2. View Cart Command
    elif text.lower() == "cart" or reply_id == "view_cart":
        send_cart(sender_phone)
        
    # 3. Checkout Command
    elif text.lower() == "checkout":
        send_checkout_confirmation(sender_phone)
        
    # 3.1 Manage Cart Command
    # Removing duplicate check here to avoid double processing if ID is sent.
    # If text is "manage cart", handle it:
    elif text.lower() == "manage cart":
        send_manage_cart_options(sender_phone)

    # 4. Handle Search (if text is not empty and not a command)
    elif text and not reply_id:
        # Check if text matches a category first
        if is_category(text):
            send_category_products(sender_phone, text)
        else:
            handle_search(sender_phone, text)

    # 5. Handle Interactive Selection
    # Logic: Prioritize ID if it looks like a valid action ID.
    # If not, and it's a list_reply, check the Title.
    
    print(f"DEBUG: Handling Interactive. ID={reply_id}, Title={reply_title}, Type={reply_type}")
    acted = False
    
    if reply_id:
        if reply_id.startswith("cat_"):
            print("DEBUG: Matched cat_")
            category = reply_id.replace("cat_", "")
            send_category_products(sender_phone, category)
            acted = True
        elif reply_id.startswith("add_"):
            print("DEBUG: Matched add_")
            product_id = reply_id.replace("add_", "")
            if add_to_cart(sender_phone, product_id):
                # send_text(sender_phone, "✅ Added to cart!")
                # User requested button to view cart
                quick_reply = {
                    "type": "quick_reply",
                    "content": {"type": "text", "text": "✅ Item added to cart!"},
                    "options": [
                        {"type": "text", "title": "View Cart", "postbackText": "view_cart"},
                        {"type": "text", "title": "Keep Shopping", "postbackText": "menu"}
                    ]
                }
                send_interactive_message(sender_phone, quick_reply)
            else:
                send_text(sender_phone, "❌ Product not found.")
            acted = True
        elif reply_id.startswith("remove_"):
            print("DEBUG: Matched remove_")
            product_id = reply_id.replace("remove_", "")
            if remove_from_cart(sender_phone, product_id):
                send_text(sender_phone, "✅ Removed from cart.")
                # Show updated cart
                send_cart(sender_phone)
            else:
                send_text(sender_phone, "❌ Item not found in cart.")
            acted = True
        elif reply_id == "manage_cart":
            # User wants to manage cart -> Show Options: Remove Item, Clear Cart, Checkout
            send_manage_cart_options(sender_phone)
            acted = True
            
        elif reply_id == "browse_categories":
            send_category_list_message(sender_phone)
            acted = True

        elif reply_id == "search_help":
            send_search_help(sender_phone)
            acted = True
            
        elif reply_id == "action_remove_item":
            send_manage_cart_list(sender_phone)
        elif reply_id == "checkout" or reply_id == "action_checkout":
            send_checkout_confirmation(sender_phone)
            acted = True

        elif reply_id == "action_place_order":
             send_order_placed(sender_phone)
             acted = True

        elif reply_id == "action_pay_now":
            send_payment_link(sender_phone)
            acted = True

        elif reply_id == "action_confirm_payment":
            send_text(sender_phone, "✅ Payment confirmed! We will process your order shortly.")
            # clear_cart(sender_phone) # Optional: clear now
            send_main_menu(sender_phone, sender_name)
            acted = True
            
        elif reply_id == "action_cancel_order":
             send_text(sender_phone, "❌ Order cancelled.")
             acted = True
             
        elif reply_id == "action_clear_cart":
             send_clear_cart_confirmation(sender_phone)
             acted = True
             
        elif reply_id == "confirm_clear_cart":
            if clear_cart(sender_phone):
                 send_text(sender_phone, "🗑 Cart cleared.")
                 send_main_menu(sender_phone, "Customer")
            acted = True
            
        elif reply_id == "cancel_clear_cart":
            send_cart(sender_phone)
            acted = True
        elif reply_id == "clear_cart":
            print("DEBUG: Matched clear_cart")
            if clear_cart(sender_phone):
                 send_text(sender_phone, "🗑 Cart cleared.")
            acted = True

    # Fallback for List Replies where ID might be message ID but Title is valid
    if not acted and reply_type == "list_reply" and reply_title:
        print("DEBUG: Checking fallback for list_reply")
        if is_category(reply_title):
            print(f"DEBUG: Title {reply_title} is category")
            send_category_products(sender_phone, reply_title)
            acted = True
        else:
            # Check if it's a product
            print(f"DEBUG: Checking product by name '{reply_title}'")
            product = get_product_by_name(reply_title)
            if product:
                print(f"DEBUG: Found product {product['id']}")
                if add_to_cart(sender_phone, product['id']):
                    quick_reply = {
                        "type": "quick_reply",
                        "content": {"type": "text", "text": f"✅ {reply_title} added to cart!"},
                        "options": [
                            {"type": "text", "title": "View Cart", "postbackText": "view_cart"},
                            {"type": "text", "title": "Keep Shopping", "postbackText": "menu"}
                        ]
                    }
                    send_interactive_message(sender_phone, quick_reply)
                    acted = True
            else:
                print("DEBUG: Product not found by name")
    
    # Just to be safe, if we still haven't acted and reply_title is a category
    if not acted and reply_title and is_category(reply_title):
         print("DEBUG: Final fallback category check")
         send_category_products(sender_phone, reply_title)

    return {"status": "ok"}


def send_main_menu(phone, name):
    cart = get_cart(phone)
    
    options = [
        {"type": "text", "title": "🛍️ Shop Categories", "postbackText": "browse_categories"},
        {"type": "text", "title": "🔍 Search", "postbackText": "search_help"}
    ]
    
    if cart and cart.get("items"):
         options.append({"type": "text", "title": "🛒 View Cart", "postbackText": "view_cart"})

    quick_reply = {
        "type": "quick_reply",
        "content": {
            "type": "text",
            "text": f"Welcome {name}! What would you like to do?"
        },
        "options": options
    }
    send_interactive_message(phone, quick_reply)


def send_category_list_message(phone):
    quick_reply = {
        "type": "list",
        "title": "Our Categories",
        "body": "Select a category to view products:",
        "msgid": "category_list",
        "globalButtons": [{"type": "text", "title": "Select Category"}],
        "items": [{
            "title": "Categories",
            "subtitle": "Select one",
            "options": [
                {"id": "cat_Vegetables", "title": "Vegetables", "description": "Fresh farm veggies", "postbackText": "cat_Vegetables"},
                {"id": "cat_Fruits", "title": "Fruits", "description": "Seasonal fruits", "postbackText": "cat_Fruits"},
                {"id": "cat_Dairy", "title": "Dairy", "description": "Milk, curd, cheese", "postbackText": "cat_Dairy"},
                {"id": "cat_Snacks", "title": "Snacks", "description": "Chips, biscuits, noodles", "postbackText": "cat_Snacks"},
                {"id": "cat_Beverages", "title": "Beverages", "description": "Juices, soft drinks", "postbackText": "cat_Beverages"}
            ]
        }]
    }
    send_interactive_message(phone, quick_reply)


def send_search_help(phone):
    quick_reply = {
        "type": "quick_reply",
        "content": {
            "type": "text",
            "text": "🔍 *Search By Name*\n\nTo find a product, simply type its name.\n\nExamples:\n• *Milk*\n• *Tomato*\n• *Maggi*"
        },
        "options": [{"type": "text", "title": "Main Menu", "postbackText": "menu"}]
    }
    send_interactive_message(phone, quick_reply)


def send_category_products(phone, category):
    products = get_products_by_category(category)
    if not products:
        send_text(phone, f"No products found in {category}.")
        return

    # WhatsApp Lists have a limit (usually 10). We'll take top 10.
    items_to_show = products[:10]
    
    rows = []
    for p in items_to_show:
        rows.append({
            "id": f"add_{p['id']}",
            "title": p['name'][:24], # Max chars
            "description": f"₹{p['price']}",
            "postbackText": f"add_{p['id']}"
        })

    list_message = {
        "type": "list",
        "title": f"Category: {category}",
        "body": "Select a product to add:",
        "msgid": f"plist_{category}",
        "globalButtons": [
            {"type": "text", "title": "Main Menu", "postbackText": "menu"}
        ],
        "items": [
            {
                "title": "Products",
                "subtitle": "Tap to add",
                "options": rows
            }
        ]
    }
    send_interactive_message(phone, list_message)


def handle_search(phone, query):
    results = search_products(query)
    if not results:
        send_text(phone, f"🔍 No products found for '{query}'")
        return

    items_to_show = results[:10]
    rows = []
    for p in items_to_show:
        rows.append({
            "id": f"add_{p['id']}",
            "title": p['name'][:24],
            "description": f"₹{p['price']}"
        })

    list_message = {
        "type": "list",
        "title": f"Search Results: {query}",
        "body": "Select an item to add to cart:",
        "msgid": f"search_{query}",

        "globalButtons": [
            {"type": "text", "title": f"Search Results ({len(rows)})"}
        ],
        "items": [
            {
                "title": "Products",
                "subtitle": "Tap to add",
                "options": rows
            }
        ]
    }
    send_interactive_message(phone, list_message)


def send_cart(phone):
    cart = get_cart(phone)
    if not cart["items"]:
        quick_reply = {
            "type": "quick_reply",
            "content": {"type": "text", "text": "🛒 Your cart is empty."},
            "options": [{"type": "text", "title": "Main Menu", "postbackText": "menu"}]
        }
        send_interactive_message(phone, quick_reply)
        return

    msg = "🛒 *Your CartRequest*\n\n"
    for item in cart["items"]:
        msg += f"• {item['name']} x{item['quantity']} = ₹{item['subtotal']}\n"
    
    msg += f"\n*Total: ₹{cart['total']}*"
    
    quick_reply = {
        "type": "quick_reply",
        "content": {
            "type": "text",
            "text": msg
        },
        "options": [
            {"type": "text", "title": "Checkout", "postbackText": "checkout"},
            {"type": "text", "title": "Manage Cart", "postbackText": "manage_cart"},
            {"type": "text", "title": "Keep Shopping", "postbackText": "menu"}
        ]
    }
    send_interactive_message(phone, quick_reply)


def send_manage_cart_options(phone):
    # Reverting to Quick Reply for direct access (User Request).
    # WhatsApp limit is 3 buttons, so removing "View Cart" (redundant if coming from View Cart).
    quick_reply = {
        "type": "quick_reply",
        "content": {
            "type": "text",
            "text": "⚙️ *Manage Cart*\nSelect an action:"
        },
        "options": [
            {"type": "text", "title": "Remove Item", "postbackText": "action_remove_item"},
            {"type": "text", "title": "Clear Cart", "postbackText": "action_clear_cart"},
            {"type": "text", "title": "Checkout", "postbackText": "checkout"}
        ]
    }
    send_interactive_message(phone, quick_reply)


def send_clear_cart_confirmation(phone):
    quick_reply = {
        "type": "quick_reply",
        "content": {
            "type": "text",
            "text": "⚠️ Are you sure you want to clear your cart?"
        },
        "options": [
            {"type": "text", "title": "Yes, Clear", "postbackText": "confirm_clear_cart"},
            {"type": "text", "title": "No, Cancel", "postbackText": "cancel_clear_cart"}
        ]
    }
    send_interactive_message(phone, quick_reply)


def send_manage_cart_list(phone):
    cart = get_cart(phone)
    if not cart["items"]:
        send_text(phone, "Cart is empty.")
        return

    rows = []
    for item in cart["items"]:
        rows.append({
            "id": f"remove_{item['id']}",
            "title": f"Remove {item['name'][:15]}",
            "description": f"Qty: {item['quantity']} | {item['subtotal']}",
            "postbackText": f"remove_{item['id']}" # Ensure ID is passed back
        })
    
    list_message = {
        "type": "list",
        "title": "Remove Item",
        "body": "Select an item to remove:",
        "msgid": "manage_cart_remove",
        "globalButtons": [{"type": "text", "title": "Back to Cart", "postbackText": "menu"}], # Use menu/view_cart
        "items": [{
            "title": "Items in Cart",
            "subtitle": "Tap to remove",
            "options": rows
        }]
    }
    send_interactive_message(phone, list_message)


def send_checkout_confirmation(phone):
    cart = get_cart(phone)
    if not cart["items"]:
        send_text(phone, "Your cart is empty! Add items to checkout.")
        return

    # Generate Summary
    msg = "📝 *Order Summary*\n\n"
    for item in cart["items"]:
        msg += f"• {item['name']} x{item['quantity']} = ₹{item['subtotal']}\n"
    
    msg += f"\n*Total Amount: ₹{cart['total']}*"
    msg += "\n\nDo you want to place this order?"

    quick_reply = {
        "type": "quick_reply",
        "content": {"type": "text", "text": msg},
        "options": [
            {"type": "text", "title": "Place Order", "postbackText": "action_place_order"},
            {"type": "text", "title": "Continue Shopping", "postbackText": "menu"}
        ]
    }
    send_interactive_message(phone, quick_reply)

def send_order_placed(phone):
    cart = get_cart(phone)
    if not cart["items"]:
        send_text(phone, "Cart is empty!")
        return

    order_id = f"ORD{int(time.time())}"
    total = cart["total"]

    # Mock Payment Link via HTTPS Redirect
    # http://localhost:8000/pay?pa=...
    from app.config import BASE_URL
    
    params = {
        "pa": UPI_ID,
        "pn": MERCHANT_NAME,
        "am": f"{total}",
        "cu": "INR",
        "tn": order_id
    }
    
    # We send an HTTPS link that WhatsApp will render as clickable.
    # When clicked, our /pay endpoint will redirect to upi://
    redirect_url = f"{BASE_URL}/pay?" + urlencode(params)

    msg = (
        "✅ *Order Placed Successfully!*\n"
        f"🆔 Order ID: *{order_id}*\n"
        f"💳 Total to Pay: ₹{total}\n\n"
        "Tap *Pay Now* below to continue payment."
    )
    
    quick_reply = {
        "type": "quick_reply",
        "content": {"type": "text", "text": msg},
        "options": [
            {"type": "text", "title": "🟢 Pay Now", "postbackText": "action_pay_now"},
            {"type": "text", "title": "✅ I Have Paid", "postbackText": "action_confirm_payment"},
             {"type": "text", "title": "❌ Cancel Order", "postbackText": "action_cancel_order"}
        ]
    }
    
    send_interactive_message(phone, quick_reply)


def send_payment_link(phone):
    cart = get_cart(phone)
    if not cart["items"]:
        send_text(phone, "Cart is empty!")
        return
        
    import time
    from app.config import BASE_URL
    from urllib.parse import urlencode

    # Regenerate ID or retrieve if we had DB. For now new timestamp is fine or could use same if we stored it.
    # Sticking to new for simplicity as we don't hold state effectively.
    order_id = f"ORD{int(time.time())}"
    total = cart["total"]
    
    params = {
        "pa": UPI_ID,
        "pn": MERCHANT_NAME,
        "am": f"{total}",
        "cu": "INR",
        "tn": order_id
    }
    
    redirect_url = f"{BASE_URL}/pay?" + urlencode(params)
    
    msg = (
        "👇 *Tap below to pay:*\n\n"
        f"{redirect_url}"
    )
    send_text(phone, msg)
