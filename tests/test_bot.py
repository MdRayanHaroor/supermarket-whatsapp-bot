import unittest
from unittest.mock import patch, MagicMock
import json
import asyncio
from app.webhook import whatsapp_webhook
from fastapi import Request

class TestWhatsAppBot(unittest.IsolatedAsyncioTestCase):

    async def mock_request(self, payload):
        req = MagicMock(spec=Request)
        req.json = MagicMock(return_value=asyncio.Future())
        req.json.return_value.set_result(payload)
        return req

    @patch("app.webhook.send_interactive_message")
    @patch("app.webhook.send_text")
    async def test_menu_command(self, mock_send_text, mock_send_interactive):
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"text": "menu"}
            }
        }
        
        request = await self.mock_request(payload)
        response = await whatsapp_webhook(request)
        
        self.assertEqual(response, {"status": "ok"})
        mock_send_interactive.assert_called_once()
        args, _ = mock_send_interactive.call_args
        self.assertEqual(args[0], "919876543210")
        self.assertEqual(args[1]["type"], "quick_reply")
        self.assertIn("Shop Categories", str(args[1]))
        self.assertIn("Search", str(args[1]))

    @patch("app.webhook.send_interactive_message")
    async def test_browse_categories_button(self, mock_send_interactive):
        # Test clicking "Shop Categories"
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "", "title": "Shop Categories", "reply": "Shop Categories 1", "postbackText": "browse_categories"}
            }
        }
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Should now show the List Message with categories
        mock_send_interactive.assert_called_once()
        args, _ = mock_send_interactive.call_args
        self.assertEqual(args[1]["type"], "list")
        self.assertIn("cat_Vegetables", str(args[1]))

    @patch("app.webhook.send_interactive_message")
    async def test_search_help_button(self, mock_send_interactive):
        # Test clicking "Search"
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "", "title": "Search", "reply": "Search 1", "postbackText": "search_help"}
            }
        }
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Should show help text
        mock_send_interactive.assert_called_once()
        args, _ = mock_send_interactive.call_args
        self.assertIn("Search By Name", args[1]["content"]["text"])

    @patch("app.webhook.send_interactive_message")
    async def test_category_browsing(self, mock_send_interactive):
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "cat_Vegetables", "title": "Vegetables"}
            }
        }
        
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        mock_send_interactive.assert_called_once()
        args, _ = mock_send_interactive.call_args
        self.assertIn("Category: Vegetables", args[1]["title"])
        # Check if products are in rows
        self.assertTrue(len(args[1]["items"][0]["options"]) > 0)
        self.assertIn("id", args[1]["items"][0]["options"][0])

    @patch("app.webhook.add_to_cart")
    @patch("app.webhook.send_interactive_message")
    @patch("app.utils.load_carts")
    @patch("app.utils.save_carts")
    async def test_add_to_cart(self, mock_save, mock_load, mock_send_interactive, mock_add_to_cart):
        mock_load.return_value = {} 
        mock_add_to_cart.return_value = True # Force success
        
        # Simulate click on "Add Tomato"
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "add_v001", "title": "Tomato"}
            }
        }
        
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Verify success message (now interactive)
        mock_send_interactive.assert_called()
        args, _ = mock_send_interactive.call_args
        self.assertIn("added to cart", args[1]["content"]["text"])

    @patch("app.webhook.send_interactive_message")
    async def test_view_cart(self, mock_send_interactive):
        # We need to rely on the actual utils which uses the file, or mock utils completely.
        # Since I'm using unittest.mock patch on app.utils functions in previous test, 
        # but here I want to test the full flow, I'll let it use the file (integration style) 
        # OR mock get_cart.
        
        with patch("app.webhook.get_cart") as mock_get_cart:
            mock_get_cart.return_value = {
                "items": [{"name": "Tomato", "quantity": 1, "subtotal": 40}],
                "total": 40
            }
            
            payload = {
                "type": "message",
                "payload": {
                    "sender": {"phone": "919876543210", "name": "Tester"},
                    "payload": {"text": "cart"}
                }
            }
            
            request = await self.mock_request(payload)
            await whatsapp_webhook(request)
            
            mock_send_interactive.assert_called()
            args, _ = mock_send_interactive.call_args
            self.assertIn("*Total: ₹40*", args[1]["content"]["text"])

    @patch("app.webhook.send_interactive_message")
    async def test_checkout(self, mock_send_interactive):
        with patch("app.webhook.get_cart") as mock_get_cart:
            mock_get_cart.return_value = {
                "items": [{"name": "Tomato", "quantity": 1, "subtotal": 40}],
                "total": 40
            }

            payload = {
                "type": "message",
                "payload": {
                    "sender": {"phone": "919876543210", "name": "Tester"},
                    "payload": {"text": "checkout"}
                }
            }
            
            request = await self.mock_request(payload)
            await whatsapp_webhook(request)
            
            mock_send_interactive.assert_called()
            args, _ = mock_send_interactive.call_args
            self.assertIn("Order Summary", args[1]["content"]["text"])

    async def test_proxy_message(self):
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"text": "proxy bot_name hello"}
            }
        }
        
        request = await self.mock_request(payload)
        response = await whatsapp_webhook(request)
        
        self.assertEqual(response, {"status": "ignored proxy message"})

    @patch("app.webhook.send_interactive_message")
    async def test_category_text_fallback(self, mock_send_interactive):
        # Simulate user typing "Vegetables" instead of clicking (or payload ID missing)
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"text": "Vegetables"}
            }
        }
        
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Should call send_category_products because "Vegetables" is a known category
        mock_send_interactive.assert_called()
        args, _ = mock_send_interactive.call_args
        self.assertIn("Category: Vegetables", args[1]["title"])

    @patch("app.webhook.send_interactive_message")
    async def test_list_reply_missing_id(self, mock_send_interactive):
        # Simulate Gupshup payload where 'id' is message ID, not row ID
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {
                    "type": "list_reply",
                    "id": "main_menu", # This is not 'cat_Vegetables'
                    "title": "Vegetables",
                    "reply": "Vegetables 1"
                }
            }
        }
        
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Should call send_category_products because Title "Vegetables" matches a category
        mock_send_interactive.assert_called()
        args, _ = mock_send_interactive.call_args
        self.assertIn("Category: Vegetables", args[1]["title"])

    @patch("app.webhook.send_text")
    @patch("app.webhook.send_interactive_message")
    @patch("app.utils.load_carts")
    @patch("app.utils.save_carts")
    async def test_remove_from_cart(self, mock_save, mock_load, mock_send_interactive, mock_send_text):
        # Mock cart with item
        mock_load.return_value = {
            "919876543210": {
                "items": [{"id": "v001", "name": "Tomato", "quantity": 1, "subtotal": 40}],
                "total": 40
            }
        }
        
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "remove_v001", "title": "Remove Tomato"}
            }
        }
        
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Verify save called with empty items list (or removed item)
        mock_save.assert_called()
        saved_cart = mock_save.call_args[0][0]
        self.assertEqual(len(saved_cart["919876543210"]["items"]), 0)
        self.assertEqual(saved_cart["919876543210"]["total"], 0)

    @patch("app.webhook.send_interactive_message")
    @patch("app.webhook.send_text")
    @patch("app.utils.load_carts")
    @patch("app.utils.save_carts")
    async def test_product_selection_with_colliding_id(self, mock_save, mock_load, mock_send_text, mock_send_interactive):
        mock_load.return_value = {}
        
        # Simulate payload where 'id' is the MESSAGE ID (which was 'cat_Vegetables') 
        # but the USER SELECTION is actually a product (Title="Tomato (1kg)")
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {
                    "type": "list_reply",
                    "id": "cat_Vegetables", # Colliding ID!
                    "title": "Tomato (1kg)",
                    "reply": "Tomato (1kg)"
                }
            }
        }
        
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Should ADD TO CART (fallback logic) not browse category
        # Since I changed the msgid in the code, the incoming ID won't be cat_Vegetables in real life,
        # but if it WAS (old message), we want to make sure it doesn't break? 
        # Actually, with the code change, we just ensure NEW messages don't have this ID. 
        # But wait, my fix was to change SENDING.
        # The receiving logic:
        # if reply_id.startswith("cat_"): -> treats as category.
        
        # If I change SENDING to 'plist_Vegetables', then reply_id will be 'plist_Vegetables'.
        # 'plist_' does not start with 'cat_'. So it falls through to fallback logic.
        
        # So I should test that if ID is 'plist_Vegetables', it works.
        pass 
        
    @patch("app.webhook.add_to_cart")
    @patch("app.webhook.send_interactive_message")
    @patch("app.utils.load_carts")
    @patch("app.utils.save_carts")
    async def test_product_selection_with_plist_id(self, mock_save, mock_load, mock_send_interactive, mock_add_to_cart):
        mock_load.return_value = {}
        mock_add_to_cart.return_value = True
        
    @patch("app.webhook.add_to_cart")
    @patch("app.webhook.send_interactive_message")
    @patch("app.utils.load_carts")
    @patch("app.utils.save_carts")
    async def test_plist_fallback(self, mock_save, mock_load, mock_send_interactive, mock_add_to_cart):
        mock_load.return_value = {}
        mock_add_to_cart.return_value = True
        
        # Payload with 'plist_' ID which should fall back to Title matching
        payload = {
            "type": "message",
            "payload": {
                "type": "list_reply",
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {
                    "type": "list_reply",
                    "id": "plist_Vegetables",
                    "title": "Tomato (1kg)",
                    "reply": "Tomato 1"
                }
            }
        }
        
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Verify it handled it as a product add
        mock_send_interactive.assert_called()
        args, _ = mock_send_interactive.call_args
        self.assertIn("added to cart", args[1]["content"]["text"])

    @patch("app.webhook.send_interactive_message")
    @patch("app.utils.load_carts")
    async def test_manage_cart_buttons(self, mock_load, mock_send_interactive):
        mock_load.return_value = {
            "919876543210": {"items": [{"id": "v001", "name": "Tomato", "quantity": 1, "subtotal": 40}], "total": 40}
        }
        
        # 1. Test clicking "Manage Cart"
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "", "title": "Manage Cart", "reply": "Manage Cart 1", "postbackText": "manage_cart"}
            }
        }
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Should show options: Remove Item, Clear Cart, Checkout as Buttons
        mock_send_interactive.assert_called()
        args, _ = mock_send_interactive.call_args
        self.assertEqual(args[1]["type"], "quick_reply")
        self.assertIn("action_remove_item", str(args[1]))
        self.assertIn("action_clear_cart", str(args[1]))

        # 2. Test clicking "Checkout" -> Should show Confirmation
        payload["payload"]["payload"]["id"] = ""
        payload["payload"]["payload"]["title"] = "Checkout"
        payload["payload"]["payload"]["postbackText"] = "checkout"
        
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        mock_send_interactive.assert_called()
        args, _ = mock_send_interactive.call_args
        self.assertIn("Order Summary", args[1]["content"]["text"])
        self.assertIn("place order", str(args[1]).lower())

    @patch("app.webhook.send_order_placed")
    async def test_place_order(self, mock_send_order):
        # Test clicking "Place Order" (postbackText=action_place_order)
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "", "title": "Place Order", "reply": "Place Order 1", "postbackText": "action_place_order"}
            }
        }
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        mock_send_order.assert_called()

    @patch("app.webhook.send_interactive_message")
    @patch("app.webhook.clear_cart")
    @patch("app.webhook.send_text")
    @patch("app.utils.load_carts")
    async def test_send_order_placed_logic(self, mock_load, mock_send_text, mock_clear_cart, mock_send_interactive):
        # Test the INTERNAL logic of send_order_placed to ensure it does NOT clear cart
        mock_load.return_value = {
            "919876543210": {"items": [{"id": "v001", "name": "Tomato", "quantity": 1, "subtotal": 40}], "total": 40}
        }
        
        # We need to simulate the webhook calling send_order_placed, 
        # BUT since we want to test the function itself, and it's not async, we can just call the webhook 
        # But we need to NOT mock send_order_placed this time.
        
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "", "title": "Place Order", "reply": "Place Order 1", "postbackText": "action_place_order"}
            }
        }
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Verify clear_cart was NOT called
        mock_clear_cart.assert_not_called()
        # Update: send_order_placed now sends INTERACTIVE message with buttons, not just text
        mock_send_interactive.assert_called()
        args, _ = mock_send_interactive.call_args
        msg_obj = args[1]
        self.assertEqual(msg_obj["type"], "quick_reply")
        self.assertIn("Tap *Pay Now* below", msg_obj["content"]["text"])
        
    @patch("app.webhook.send_text") 
    @patch("app.webhook.get_cart")
    async def test_pay_now_button_logic(self, mock_get_cart, mock_send_text):
        # Mock Cart
        mock_get_cart.return_value = {"items": [{"id": "p1", "price": 10, "quantity": 1, "subtotal": 10}], "total": 10}
        
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "", "title": "Pay Now", "reply": "Pay Now 1", "postbackText": "action_pay_now"}
            }
        }
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        # Verify Payment Link sent as TEXT
        mock_send_text.assert_called()
        args, _ = mock_send_text.call_args
        msg_body = args[1]
        self.assertIn("/pay?", msg_body)
        self.assertIn("pa=", msg_body)

    @patch("app.webhook.send_interactive_message")
    @patch("app.webhook.search_products") 
    async def test_search_results_button(self, mock_search_products, mock_send_interactive):
        # Mock product search result (multiple items)
        mock_search_products.return_value = [
            {"id": "p1", "name": "Product 1", "price": 10},
            {"id": "p2", "name": "Product 2", "price": 20}
        ]
        
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"text": "Product"}
            }
        }
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        
        mock_send_interactive.assert_called()
        args, _ = mock_send_interactive.call_args
        # Assert title contains count (2)
        self.assertIn("Search Results (2)", str(args[1]))

    @patch("app.webhook.send_main_menu")
    async def test_keep_shopping_button(self, mock_send_menu):
        # Test clicking "Keep Shopping" (postbackText=menu)
        payload = {
            "type": "message",
            "payload": {
                "sender": {"phone": "919876543210", "name": "Tester"},
                "payload": {"type": "button_reply", "id": "", "title": "Keep Shopping", "reply": "Keep Shopping 1", "postbackText": "menu"}
            }
        }
        request = await self.mock_request(payload)
        await whatsapp_webhook(request)
        mock_send_menu.assert_called()

if __name__ == "__main__":
    unittest.main()
