"""
Stripe Webhook Microservice
Receives charge.succeeded events and logs sales to Google Sheets
"""

import os
from datetime import datetime

import gspread
import stripe
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from google.oauth2.service_account import Credentials

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Stripe Webhook Service",
    description="Receives Stripe webhooks and logs sales to Google Sheets",
    version="1.0.0"
)

# Configure Stripe
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")

# Google Sheets configuration
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
SERVICE_ACCOUNT_FILE = "service_account.json"

# Google Sheets scopes
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]


def get_google_sheet():
    """
    Initialize and return Google Sheets client.
    Supports both local file and environment variable for credentials.
    """
    try:
        credentials = None
        
        # Try to use local service account file first (for local development)
        if os.path.exists(SERVICE_ACCOUNT_FILE):
            credentials = Credentials.from_service_account_file(
                SERVICE_ACCOUNT_FILE,
                scopes=SCOPES
            )
        else:
            # Use environment variable (for cloud deployment like Render)
            google_creds_json = os.getenv("GOOGLE_CREDENTIALS_JSON")
            if google_creds_json:
                import json
                creds_dict = json.loads(google_creds_json)
                credentials = Credentials.from_service_account_info(
                    creds_dict,
                    scopes=SCOPES
                )
            else:
                raise Exception(
                    "No Google credentials found. "
                    "Provide either 'service_account.json' file or "
                    "'GOOGLE_CREDENTIALS_JSON' environment variable."
                )
        
        client = gspread.authorize(credentials)
        sheet = client.open_by_url(GOOGLE_SHEET_URL)
        return sheet.sheet1  # Use first worksheet
    except Exception as e:
        raise Exception(f"Failed to connect to Google Sheets: {str(e)}")


def add_sale_to_sheet(charge_data: dict):
    """
    Add a sale record to Google Sheets.
    
    Args:
        charge_data: Dictionary containing charge information from Stripe
    """
    try:
        worksheet = get_google_sheet()
        
        # Extract email from multiple possible sources
        email = charge_data.get("receipt_email")
        if not email or email == "":
            # Try billing_details
            billing_details = charge_data.get("billing_details", {})
            email = billing_details.get("email") if billing_details else None
        
        if not email or email == "":
            # Try to get from customer object (if customer ID exists)
            customer_id = charge_data.get("customer")
            if customer_id:
                try:
                    customer = stripe.Customer.retrieve(customer_id)
                    email = customer.get("email")
                except:
                    pass
        
        # Extract relevant data from charge
        row = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),  # Timestamp
            charge_data.get("id", "N/A"),                   # Charge ID
            charge_data.get("amount", 0) / 100,             # Amount (convert from cents)
            charge_data.get("currency", "N/A").upper(),     # Currency
            email if email else "N/A",                      # Customer email
            charge_data.get("description", "N/A"),          # Description
            charge_data.get("payment_method", "N/A"),       # Payment method
            "succeeded"                                      # Status
        ]
        
        # Append row to sheet
        worksheet.append_row(row, value_input_option="USER_ENTERED")
        
        return True
    except Exception as e:
        raise Exception(f"Failed to add sale to sheet: {str(e)}")


@app.get("/")
async def root():
    """
    Health check endpoint.
    """
    return {
        "status": "ok",
        "message": "Stripe Webhook Service is running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """
    Detailed health check endpoint.
    """
    health_status = {
        "stripe": False,
        "google_sheets": False
    }
    
    # Check Stripe configuration
    if stripe.api_key:
        health_status["stripe"] = True
    
    # Check Google Sheets connection
    try:
        get_google_sheet()
        health_status["google_sheets"] = True
    except Exception:
        pass
    
    return {
        "status": "healthy" if all(health_status.values()) else "degraded",
        "services": health_status
    }


@app.post("/webhooks/stripe")
async def stripe_webhook(request: Request):
    """
    Handle incoming Stripe webhooks.
    Processes charge.succeeded events and logs to Google Sheets.
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    # Verify webhook signature for security
    if STRIPE_WEBHOOK_SECRET:
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, STRIPE_WEBHOOK_SECRET
            )
        except stripe.error.SignatureVerificationError as e:
            raise HTTPException(status_code=400, detail=f"Invalid signature: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Webhook error: {str(e)}")
    else:
        # If no webhook secret configured, parse payload directly (not recommended for production)
        import json
        try:
            event = json.loads(payload)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON payload")
    
    # Handle specific event types
    event_type = event.get("type") if isinstance(event, dict) else event.type
    
    if event_type == "charge.succeeded":
        # Extract charge data
        charge_data = event.get("data", {}).get("object", {}) if isinstance(event, dict) else event.data.object
        
        try:
            add_sale_to_sheet(charge_data)
            print(f"✅ Sale recorded: {charge_data.get('id')} - {charge_data.get('amount', 0) / 100} {charge_data.get('currency', '').upper()}")
        except Exception as e:
            print(f"❌ Error recording sale: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to record sale: {str(e)}")
    
    else:
        # Log other events but don't process them
        print(f"ℹ️ Received event: {event_type} (not processed)")
    
    return {"status": "success", "event_type": event_type}


@app.post("/test/add-sale")
async def test_add_sale():
    """
    Test endpoint to manually add a sample sale (for debugging).
    Remove this endpoint in production!
    """
    test_charge = {
        "id": "ch_test_123456789",
        "amount": 2999,  # $29.99 in cents
        "currency": "usd",
        "receipt_email": "test@example.com",
        "description": "Test purchase",
        "payment_method": "pm_card_visa"
    }
    
    try:
        add_sale_to_sheet(test_charge)
        return {"status": "success", "message": "Test sale added to sheet"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
