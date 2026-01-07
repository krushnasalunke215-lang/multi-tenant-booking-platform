import os
import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

# Load env manually since we are running standalone
load_dotenv('backend/.env')

def send_test_email(tenant_id):
    conn = sqlite3.connect('backend/gymbot.db')
    cursor = conn.cursor()
    cursor.execute("SELECT name, owner_email FROM tenants WHERE id = ?", (tenant_id,))
    tenant = cursor.fetchone()
    conn.close()
    
    if not tenant:
        print(f"Tenant {tenant_id} not found")
        return

    gym_name = tenant[0]
    to_email = tenant[1]
    
    print(f"Testing Email for {gym_name} -> {to_email}")
    
    smtp_email = os.getenv("SMTP_EMAIL")
    smtp_password = os.getenv("SMTP_PASSWORD")
    
    msg = MIMEMultipart()
    msg['From'] = smtp_email
    msg['To'] = to_email
    msg['Subject'] = f"TEST EMAIL for {gym_name}"
    msg.attach(MIMEText("This is a test to verify Gym B email settings.", 'plain'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(smtp_email, smtp_password)
        server.sendmail(smtp_email, to_email, msg.as_string())
        server.quit()
        print("✅ SUCCESS: Email Sent")
    except Exception as e:
        print(f"❌ FAILURE: {e}")

# Test Gym B (ID 2)
send_test_email(2)
