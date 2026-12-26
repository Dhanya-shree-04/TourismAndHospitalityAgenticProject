import os
import json
import uuid
import qrcode

from dotenv import load_dotenv
from groq import Groq

from .prompt import EMERGENCY_PROMPT


# Load .env
load_dotenv()

# Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def emergency_agent(destination, travelers, emergency_type):
    """
    Handles a travel emergency and generates
    an emergency alert + emergency ID + QR card.
    """

    # Create unique emergency ID
    emergency_id = "EMG-" + uuid.uuid4().hex[:6].upper()

    # Prepare input for Groq
    user_input = f"""
    Destination: {destination}
    Number of Travelers: {travelers}
    Emergency Type: {emergency_type}
    Emergency ID: {emergency_id}
    """

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": EMERGENCY_PROMPT
                },
                {
                    "role": "user",
                    "content": user_input
                }
            ],
            temperature=0.2
        )

        result = response.choices[0].message.content.strip()

        # Remove markdown JSON if model adds it
        result = result.replace("```json", "").replace("```", "").strip()

        emergency_data = json.loads(result)

        # Make sure our generated ID is used
        emergency_data["emergency_id"] = emergency_id

        # QR data
        qr_data = f"""
EMERGENCY INFORMATION

Emergency ID: {emergency_id}
Emergency Type: {emergency_data.get("emergency_type")}
Destination: {destination}
Travelers: {travelers}

Emergency Message:
{emergency_data.get("emergency_message")}

Emergency Contacts:
112 - National Emergency
108 - Ambulance
101 - Fire
"""

        # Create bookings folder if it doesn't exist
        os.makedirs("emergency_cards", exist_ok=True)

        # Generate QR
        qr = qrcode.make(qr_data)

        qr_path = f"emergency_cards/{emergency_id}.png"
        qr.save(qr_path)

        emergency_data["qr_code"] = qr_path

        return emergency_data

    except Exception as e:
        print("Emergency Agent Error:", e)
        return None