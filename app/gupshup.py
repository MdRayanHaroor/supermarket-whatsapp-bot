import json
import requests
from app.config import GUPSHUP_API_KEY, GUPSHUP_SOURCE, GUPSHUP_SEND_URL


def send_text(phone: str, text: str):
    message_obj = {
        "type": "text",
        "text": text
    }

    payload = {
        "channel": "whatsapp",
        "source": GUPSHUP_SOURCE,
        "destination": phone,
        "message": json.dumps(message_obj),   # 👈 IMPORTANT
        "src.name": "supermarketbottest"
    }

    headers = {
        "apikey": GUPSHUP_API_KEY,
        "Content-Type": "application/x-www-form-urlencoded"
    }

    response = requests.post(
        GUPSHUP_SEND_URL,
        data=payload,
        headers=headers
    )

    print("Send response:", response.status_code, response.text)


def send_interactive_message(phone: str, message_obj: dict):
    payload = {
        "channel": "whatsapp",
        "source": GUPSHUP_SOURCE,
        "destination": phone,
        "message": json.dumps(message_obj),
        "src.name": "supermarketbottest"
    }

    headers = {
        "apikey": GUPSHUP_API_KEY,
        "Content-Type": "application/x-www-form-urlencoded"
    }

    response = requests.post(
        GUPSHUP_SEND_URL,
        data=payload,
        headers=headers
    )

    print("Send Interactive Response:", response.status_code, response.text)
