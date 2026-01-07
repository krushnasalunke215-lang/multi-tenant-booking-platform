import os
import sqlite3
import yaml
import logging
import json
import re
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Request, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import Query
import httpx
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# --- Logging Setup ---
logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING) # Hide Token URLs
logger = logging.getLogger(__name__)

app = FastAPI(
    title="GymBot Agency API",
    description="Multi-Tenant Backend for Gym Chatbot",
    version="2.0.0"
)

from fastapi.middleware.cors import CORSMiddleware

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Configuration & Init ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
from dotenv import load_dotenv
load_dotenv(os.path.join(BASE_DIR, ".env"))

DB_PATH = os.path.join(BASE_DIR, "gymbot.db")
INTENTS_FILE = os.path.join(BASE_DIR, "intents.yml")
RESPONSES_FILE = os.path.join(BASE_DIR, "responses.yml")

# Global State (Session storage remains in memory for now, keyed by unique user_id)
SESSIONS = {}  # { user_id: { "step": "step_name", "data": {}, "first_name": "...", "tenant_id": 1 } }

# Load Default Defaults (for seeding)
with open(INTENTS_FILE, "r", encoding="utf-8") as f:
    DEFAULT_INTENTS = yaml.safe_load(f).get("intents", [])

with open(RESPONSES_FILE, "r", encoding="utf-8") as f:
    DEFAULT_RESPONSES = yaml.safe_load(f)

# --- DB Helpers (Tenant & Config) ---
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def db_get_tenant_by_token(token: str) -> Optional[dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tenants WHERE telegram_bot_token = ?", (token,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def db_get_tenant_by_slug(slug: str) -> Optional[dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tenants WHERE slug = ?", (slug,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def db_get_tenant_by_wa_id(phone_id: str) -> Optional[dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tenants WHERE whatsapp_phone_id = ?", (phone_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def db_get_tenant_config(tenant_id: int) -> dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT config_json FROM tenant_config WHERE tenant_id = ?", (tenant_id,))
    row = cursor.fetchone()
    conn.close()
    if row and row["config_json"]:
        return json.loads(row["config_json"])
    return {"intents": DEFAULT_INTENTS, "responses": DEFAULT_RESPONSES}

# --- NLP Helper (Dynamic) ---
def match_intent(text: str, intents: List[dict]) -> Optional[str]:
    text_lower = text.lower()
    for intent in intents:
        for keyword in intent["keywords"]:
            pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"
            if re.search(pattern, text_lower):
                return intent["name"]
    return None

def get_response_text(key: str, responses: dict, **kwargs) -> str:
    resp = responses.get(key, responses.get("error_generic", {"message": "Error"}))
    msg = resp.get("message", "")
    cta = resp.get("cta", "")
    full_msg = f"{msg}\n{cta}".strip()
    try:
        return full_msg.format(**kwargs)
    except KeyError:
        return full_msg

# --- Email Helper ---
def send_email(to_email: str, subject: str, body: str):
    smtp_email = os.getenv("SMTP_EMAIL")
    smtp_password = os.getenv("SMTP_PASSWORD")
    
    if not smtp_email or not smtp_password:
        print("WARNING: SMTP credentials missing. Email not sent.")
        return

    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(smtp_email, smtp_password)
        text = msg.as_string()
        server.sendmail(smtp_email, to_email, text)
        server.quit()
        print(f"✅ Email sent successfully to {to_email}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

# --- Notification Service ---
class NotificationService:
    @staticmethod
    def notify_owner(tenant_id: int, booking_data: dict):
        # 1. Fetch Owner Info
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name, owner_email, owner_phone FROM tenants WHERE id = ?", (tenant_id,))
        tenant = cursor.fetchone()
        conn.close()
        
        if not tenant:
            logger.error(f"Notification Failed: Tenant {tenant_id} not found.")
            return

        print(f"DEBUG: NotificationService Called for Tenant {tenant_id}")
        gym_name = tenant["name"]
        owner_email = tenant["owner_email"]
        print(f"DEBUG: Owner Email from DB: {owner_email}")
        
        # 2. Construct Message
        subject = f"🚀 New Lead for {gym_name}!"
        body = f"""
        Good news! You have a new booking.
        
        Lead Details:
        - Name: {booking_data.get('name')}
        - Interest: {booking_data.get('branch')}
        - Trainer Preference: {booking_data.get('trainer_pref')}
        - Time: {booking_data.get('run_time')}
        
        Follow up with them to close the sale!
        """
        
        # 3. Log to Console (The "Lead Magnet" Effect)
        print("\n" + "="*40)
        print(f"💰 LEAD MAGNET ALERT for {gym_name}")
        print(f"📧 To: {owner_email}")
        print(f"📄 Subject: {subject}")
        print("-" * 20)
        print(body.strip())
        print("="*40 + "\n")
        
        # 4. Email / SMS stub (Real Implementation)
        if os.getenv("SMTP_EMAIL"):
             print("Attempting to send real email...")
             send_email(owner_email, subject, body)

# --- Booking Flow Logic (Tenant Aware) ---
def handle_booking_flow(user_id: str, text: str, tenant_id: int, config: dict) -> str:
    session = SESSIONS.get(user_id)
    step = session["step"]
    data = session["data"]
    text_lower = text.lower()
    responses = config.get("responses", {})

    # Global Cancel
    if text_lower == "cancel":
        del SESSIONS[user_id]
        return "Booking cancelled. " + get_response_text("fallback", responses)

    if step == "START":
        SESSIONS[user_id]["step"] = "NAME"
        # Smart Capture: If user started with "Friday 5pm", save it now.
        if "yes" not in text_lower and (any(char.isdigit() for char in text) or "pm" in text_lower or "am" in text_lower):
            data["run_time"] = text
            
        return get_response_text("booking_start", responses)

    elif step == "NAME":
        if len(text) < 2:
            return "Please enter a valid full name."
        data["name"] = text
        SESSIONS[user_id]["step"] = "BRANCH"
        # If response not found, fallback to generic
        return get_response_text("booking_branch", responses)

    elif step == "BRANCH":
        # Check Branch logic (Ideally this should also be config driven, but hardcoded for MVP)
        if "downtown" in text_lower:
            data["branch"] = "Downtown Gym"
        elif "uptown" in text_lower:
            data["branch"] = "Uptown Fitness"
        else:
            return "Please select 'Downtown Gym' or 'Uptown Fitness'."
        
        SESSIONS[user_id]["step"] = "TRAINER"
        return get_response_text("booking_trainer_gender", responses)

    elif step == "TRAINER":
        if "male" in text_lower and "female" not in text_lower:
            data["trainer_pref"] = "Male"
        elif "female" in text_lower:
            data["trainer_pref"] = "Female"
        elif "no" in text_lower or "none" in text_lower or "preference" in text_lower:
             data["trainer_pref"] = "No Preference"
        else:
            return "Please reply with 'Male', 'Female', or 'No Preference'."
        
        
        # Optimization: If we already have time (captured at start), skip asking for it
        if data.get("run_time"):
            SESSIONS[user_id]["step"] = "CONFIRM"
            return get_response_text("booking_confirmation", responses, **data)
        else:
            SESSIONS[user_id]["step"] = "TIME"
            return get_response_text("booking_time", responses)

    elif step == "TIME":
        if len(text) < 3:
             return "Please specify a valid time."
             
        # Check unique (tenant isolated)
        if db_check_duplicate(data["name"], text, tenant_id):
             return get_response_text("duplicate_error", responses)
             
        data["run_time"] = text
        SESSIONS[user_id]["step"] = "CONFIRM"
        return get_response_text("booking_confirmation", responses, **data)

    elif step == "CONFIRM":
        if "yes" in text_lower:
            detail_string = f"{data['branch']} | {data['trainer_pref']} | {data['run_time']}"
            db_insert_booking(data["name"], detail_string, tenant_id)
            del SESSIONS[user_id]
            
            # --- Trigger Owner Notification ---
            NotificationService.notify_owner(tenant_id, data)
            
            return get_response_text("booking_success", responses)
        elif "no" in text_lower:
            del SESSIONS[user_id]
            return "Booking cancelled. " + get_response_text("fallback", responses)
        else:
            return "Please reply 'Yes' to confirm or 'No' to cancel."

    return get_response_text("error_generic", responses)


def process_user_message(user_id: str, text: str, tenant_id: int) -> dict:
    # Load Config
    config = db_get_tenant_config(tenant_id)
    intents = config.get("intents", [])
    responses = config.get("responses", {})

    # 1. Check Session
    if user_id in SESSIONS:
        # Verify Session belongs to same tenant (crucial for shared platforms, though user_id usually unique per platform)
        if SESSIONS[user_id].get("tenant_id") != tenant_id:
             # Reset if crossing tenants (rare edge case)
             del SESSIONS[user_id]
        else:
            last_active = SESSIONS[user_id].get("last_active")
            if last_active and datetime.now() - last_active > timedelta(minutes=10):
                del SESSIONS[user_id]
                return {"intent": "timeout", "reply": get_response_text("session_timeout", responses)}
            
            SESSIONS[user_id]["last_active"] = datetime.now()
            
            # Contextual Handling (e.g. "Yes" after "Show Fees")
            last_intent = SESSIONS[user_id].get("last_intent")
            if last_intent in ["show_fees", "show_schedule"]:
                text_lower = text.lower()
                # If they say "yes" or provide a time/day, assume they want to book
                if "yes" in text_lower or any(char.isdigit() for char in text) or "pm" in text_lower or "am" in text_lower:
                     del SESSIONS[user_id]["last_intent"] # Prevent loop on future steps
                     SESSIONS[user_id]["step"] = "START" # Force start booking
                     reply = handle_booking_flow(user_id, text, tenant_id, config)
                     return {"intent": "booking_flow", "reply": reply}

            # Interrupts
            interrupt_intent = match_intent(text, intents)
            if interrupt_intent in ["show_fees", "show_schedule", "help", "cancel_flow", "greeting", "book_class"]:
                 del SESSIONS[user_id]
            else:
                 reply = handle_booking_flow(user_id, text, tenant_id, config)
                 return {"intent": "booking_flow", "reply": reply}

    # 2. Match Intent
    intent_name = match_intent(text, intents)
    
    if intent_name == "book_class":
        SESSIONS[user_id] = {"step": "START", "data": {}, "last_active": datetime.now(), "tenant_id": tenant_id}
        reply = handle_booking_flow(user_id, text, tenant_id, config)
    elif intent_name in ["show_fees", "show_schedule", "greeting", "cancel_flow", "help", "trainer_availability"]:
        # Direct response
        # Mapping intent_name directly to response key is convention
        if intent_name == "help": key = "help_message"
        else: key = intent_name
        reply = get_response_text(key, responses)
        
        # Save state so we can catch "Yes" next time
        SESSIONS[user_id] = {"step": "IDLE", "data": {}, "last_active": datetime.now(), "tenant_id": tenant_id, "last_intent": intent_name}
    else:
        intent_name = "fallback"
        reply = get_response_text("fallback", responses)

    return {"intent": intent_name, "reply": reply}


# --- DB Operations (Tenant Isolated) ---

def db_insert_booking(user_name: str, class_time: str, tenant_id: int) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO bookings (user_name, class_time, tenant_id) VALUES (?, ?, ?)",
        (user_name, class_time, tenant_id)
    )
    booking_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return booking_id

def db_check_duplicate(user_name: str, class_time: str, tenant_id: int) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id FROM bookings WHERE user_name = ? AND class_time = ? AND tenant_id = ? AND status != 'cancelled'",
        (user_name, class_time, tenant_id)
    )
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def db_list_bookings(tenant_id: int) -> List[dict]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM bookings WHERE tenant_id = ? AND status != 'cancelled'", (tenant_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def db_cancel_booking(booking_id: int, tenant_id: int) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM bookings WHERE id = ? AND tenant_id = ?", (booking_id, tenant_id))
    if not cursor.fetchone():
        conn.close()
        return False
    cursor.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
    conn.commit()
    conn.close()
    return True

def db_get_summary(tenant_id: int) -> dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as count FROM bookings WHERE tenant_id = ? AND status != 'cancelled'", (tenant_id,))
    total = cursor.fetchone()["count"]
    
    cursor.execute("SELECT COUNT(*) as count FROM bookings WHERE tenant_id = ? AND status = 'cancelled'", (tenant_id,))
    cancelled = cursor.fetchone()["count"]
    
    cursor.execute("SELECT class_time, COUNT(*) as count FROM bookings WHERE tenant_id = ? AND status != 'cancelled' GROUP BY class_time ORDER BY count DESC LIMIT 1", (tenant_id,))
    row = cursor.fetchone()
    popular = row["class_time"] if row else None
    
    conn.close()
    return {"total_bookings": total, "cancellations": cancelled, "popular_time": popular}


# --- Models ---
class MessageRequest(BaseModel):
    message: str
    user_id: Optional[str] = "web_user"
    tenant_id: Optional[int] = 1 # Default for web test

class MessageResponse(BaseModel):
    intent: str
    reply: str

class BookingCreate(BaseModel):
    user_name: str
    class_time: str
    tenant_id: Optional[int] = 1

class Booking(BaseModel):
    id: int
    user_name: str
    class_time: str
    status: str
    tenant_id: int

class TelegramChat(BaseModel):
    id: int

class TelegramMessage(BaseModel):
    chat: TelegramChat
    text: Optional[str] = None

class TelegramUpdate(BaseModel):
    update_id: int
    message: Optional[TelegramMessage] = None

class BookingSummary(BaseModel):
    total_bookings: int
    popular_time: Optional[str]
    cancellations: int

# --- Endpoints ---

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/message", response_model=MessageResponse, tags=["Chat"])
def handle_message_endpoint(req: MessageRequest):
    # For web interface testing, we accept tenant_id in payload or default to 1
    result = process_user_message(req.user_id, req.message, req.tenant_id)
    return result

# --- Agency Admin Endpoints ---
@app.get("/admin/bookings/summary", response_model=BookingSummary, tags=["Admin"])
def admin_summary(tenant_id: int = 1):
    return db_get_summary(tenant_id)

# --- Webhooks (Dynamic) ---

# Telegram: /telegram/webhook/{slug}
@app.post("/telegram/webhook/{slug}", tags=["Telegram"])
async def telegram_webhook(slug: str, update: TelegramUpdate):
    # 1. Tenant Resolution & Logging
    print(f"Incoming Telegram update for tenant: {slug}")
    
    tenant = db_get_tenant_by_slug(slug)
    if not tenant:
        print(f"WARNING: Unknown Tenant Slug: {slug}. Returning 200 to satisfy Telegram.")
        return {"status": "ignored", "reason": "unknown_tenant"}  # Returns 200 OK implicitly
    
    tenant_id = tenant["id"]
    token = tenant["telegram_bot_token"] # Need token to reply!
    
    print(f"DEBUG: Identified Tenant: {tenant['name']} (ID: {tenant_id})")

    if not update.message or not update.message.text:
         return {"status": "ignored"}
    
    chat_id = str(update.message.chat.id)
    text = update.message.text
    
    try:
        result = process_user_message(chat_id, text, tenant_id)
        reply_text = result["reply"]
        
        # Send Reply using the token stored in DB for this tenant
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json={"chat_id": chat_id, "text": reply_text})
            print(f"DEBUG: Telegram Reply Sent: {resp.status_code}")
            
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

    return {"status": "ok"}

# --- Standard Bookings Endpoints ---
@app.post("/book", status_code=201, response_model=dict, tags=["Bookings"])
def create_booking_direct(booking: BookingCreate):
    booking_id = db_insert_booking(booking.user_name, booking.class_time, booking.tenant_id or 1)
    return {"status": "booked", "booking_id": booking_id}

@app.get("/bookings", response_model=List[Booking], tags=["Bookings"])
def list_bookings(tenant_id: int = 1):
    return db_list_bookings(tenant_id)

@app.post("/cancel/{booking_id}", tags=["Bookings"])
def cancel_booking(booking_id: int, tenant_id: int = 1):
    success = db_cancel_booking(booking_id, tenant_id)
    if not success:
        raise HTTPException(status_code=404, detail="Booking not found")
    return {"status": "cancelled", "booking_id": booking_id}

@app.get("/admin/bookings/summary", response_model=BookingSummary, tags=["Admin"])
def admin_summary(tenant_id: int = 1):
    return db_get_summary(tenant_id)

# --- Agency Endpoints ---
class TenantCreate(BaseModel):
    name: str
    slug: str
    telegram_bot_token: str
    owner_email: str
    owner_phone: Optional[str] = None
    initial_config: Optional[dict] = None

@app.post("/agency/register", tags=["Agency"])
def register_tenant(tenant: TenantCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO tenants (name, slug, telegram_bot_token, owner_email, owner_phone)
            VALUES (?, ?, ?, ?, ?)
        """, (tenant.name, tenant.slug, tenant.telegram_bot_token, tenant.owner_email, tenant.owner_phone))
        tenant_id = cursor.lastrowid
        
        config = tenant.initial_config or {"intents": DEFAULT_INTENTS, "responses": DEFAULT_RESPONSES}
        cursor.execute("INSERT INTO tenant_config (tenant_id, config_json) VALUES (?, ?)", 
                       (tenant_id, json.dumps(config)))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Tenant with these tokens/slug already exists.")
    finally:
        conn.close()
    return {"status": "created", "tenant_id": tenant_id, "name": tenant.name, "slug": tenant.slug}


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    # Schema ... (Same as before)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            class_time TEXT NOT NULL,
            status TEXT DEFAULT 'confirmed',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            tenant_id INTEGER DEFAULT 1
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tenants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            slug TEXT UNIQUE,
            telegram_bot_token TEXT UNIQUE,
            owner_email TEXT,
            owner_phone TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tenant_config (
            tenant_id INTEGER PRIMARY KEY,
            config_json TEXT,
            FOREIGN KEY(tenant_id) REFERENCES tenants(id)
        )
    """)
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
