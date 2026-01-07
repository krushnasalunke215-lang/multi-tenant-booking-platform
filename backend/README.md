# GymBot API

## Telegram Webhook Setup

To connect a real Telegram bot to this local server, you can use `ngrok`.

1. **Install ngrok**: https://ngrok.com/download
2. **Start your FastAPI server**:
   ```bash
   uvicorn app:app --reload
   ```
3. **Start ngrok** (forwarding to port 8000):
   ```bash
   ngrok http 8000
   ```
4. **Copy the HTTPS URL** (e.g., `https://1234-56-78.ngrok-free.app`).
5. **Set the Webhook** using your Browser or curl (replace `<YOUR_BOT_TOKEN>` and `<NGROK_URL>`):
   ```bash
   curl -F "url=<NGROK_URL>/telegram/webhook" https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook
   ```

Now, when you send a message to your bot on Telegram, ngrok will forward it to your local `/telegram/webhook` endpoint.
