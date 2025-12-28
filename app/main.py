from fastapi import FastAPI
from app.webhook import router as whatsapp_router

app = FastAPI(title="WhatsApp Supermarket Bot")

app.include_router(whatsapp_router)


@app.get("/")
def health():
    return {"status": "running"}

@app.get("/pay")
def payment_redirect(pa: str, pn: str, am: str, tn: str, cu: str = "INR"):
    """
    Redirects HTTPS traffic to the upi:// app scheme.
    """
    # Construct the UPI URL
    # Note: simple string concatenation or urlencode can be used.
    # We must preserve the params exactly.
    from urllib.parse import urlencode
    
    params = {
        "pa": pa,
        "pn": pn,
        "am": am,
        "cu": cu,
        "tn": tn
    }
    upi_url = "upi://pay?" + urlencode(params)
    
    html_content = f"""
    <html>
        <head>
            <title>Redirecting to Payment...</title>
            <meta http-equiv="refresh" content="0; url={upi_url}" />
            <script>
                window.location.href = "{upi_url}";
            </script>
        </head>
        <body style="display:flex; justify-content:center; align-items:center; height:100vh; font-family:sans-serif;">
            <div style="text-align:center;">
                <h2>Redirecting to Payment...</h2>
                <p>If not redirected, <a href="{upi_url}">click here</a>.</p>
            </div>
        </body>
    </html>
    """
    from fastapi.responses import HTMLResponse
    return HTMLResponse(content=html_content, status_code=200)
