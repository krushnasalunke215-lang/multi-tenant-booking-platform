import yaml
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INTENTS_FILE = os.path.join(BASE_DIR, "backend/intents.yml")

with open(INTENTS_FILE, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)
    INTENTS = config.get("intents", [])

def match_intent(text: str):
    text_lower = text.lower()
    print(f"DEBUG: Checking '{text_lower}' against intents...")
    for intent in INTENTS:
        for keyword in intent["keywords"]:
            if keyword in text_lower:
                print(f"DEBUG: Matched '{keyword}' in intent '{intent['name']}'")
                return intent["name"]
    return None

result = match_intent("hi")
print(f"Result: {result}")
