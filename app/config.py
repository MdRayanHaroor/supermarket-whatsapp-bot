import os
from dotenv import load_dotenv

load_dotenv()

GUPSHUP_API_KEY = os.getenv("GUPSHUP_API_KEY")
GUPSHUP_SOURCE = os.getenv("GUPSHUP_SOURCE")
GUPSHUP_SRC_NAME = os.getenv("GUPSHUP_SRC_NAME", "supermarketbot")

# Payment Config
UPI_ID = os.getenv("UPI_ID", "supermarket@upi")
MERCHANT_NAME = os.getenv("MERCHANT_NAME", "SuperMarket")
# Public URL for Payment Redirect (Default to localhost for testing, but should be ngrok/domain in prod)
BASE_URL = os.getenv("BASE_URL", "https://breezeless-reginia-unretroactively.ngrok-free.dev")
GUPSHUP_SEND_URL = "https://api.gupshup.io/wa/api/v1/msg"
