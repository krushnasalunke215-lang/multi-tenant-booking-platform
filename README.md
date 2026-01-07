# 🤖 Gym-Chatbot MVP

A pragmatic, open-source chatbot for gym management. Built with FastAPI and ready for the real world.

![Demo GIF Placeholder](https://via.placeholder.com/800x400?text=GymBot+Demo+GIF+Here)
*(Add your recorded demo GIF here)*

## 🚀 Key Features
- **FastAPI Backend**: robust and fast API with Python 3.11.
- **SQLite Database**: simple, persistent storage (easily swappable for Postgres).
- **Telegram Integration**: webhook-ready bot logic.
- **Dockerized**: up and running in one command.

---

## 🛠️ Tech Stack
- **Backend**: FastAPI
- **Database**: SQLite
- **Infrastructure**: Docker & Docker Compose
- **Testing**: Pytest

---

## 🏃‍♂️ Quick Start

### Option 1: Docker (Recommended)
The easiest way to get running.

```bash
# 1. Build and start services
docker-compose up --build

# 2. Access API Docs
# Go to http://localhost:8000/docs
```

### Option 2: Local Development
If you prefer running without Docker.

```bash
# 1. Setup Python environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r backend/requirements.txt

# 2. Run the server
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

---

## 📡 Telegram Bot Setup (Ngrok)

To test the bot locally with Telegram, you need to expose your local server to the internet.

1.  **Install Ngrok**: [Download here](https://ngrok.com/download).
2.  **Start Ngrok**:
    ```bash
    ngrok http 8000
    ```
3.  **Set Webhook**:
    Copy your generic https URL (e.g., `https://xxxx.ngrok-free.app`) and run:
    ```bash
    curl -F "url=<YOUR_NGROK_URL>/telegram/webhook" https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook
    ```

---

## ☁️ Deployment Notes

### Railway / Render
1.  Connect your GitHub repo.
2.  Set `Start Command`: `uvicorn app:app --host 0.0.0.0 --port $PORT` (for backend).
3.  Set environment variables (if any).
4.  Railway will auto-detect `requirements.txt`.

### Vercel (Frontend/Backend split)
-   Deploy the frontend (if applicable) to Vercel.
-   Deploy the backend to Railway/Render/Fly.io as Vercel Serverless Functions have limits for long-running bots, though they can handle simple webhook responses.

---

## 🧪 Running Tests

```bash
pytest
```
