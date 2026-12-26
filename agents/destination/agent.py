import os
import json

from dotenv import load_dotenv
from groq import Groq

from .tools import search_destination
from .prompts import DESTINATION_AGENT_PROMPT


# ---------------------------------
# Load environment variables
# ---------------------------------

load_dotenv()


# ---------------------------------
# Create Groq client
# ---------------------------------

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found in .env file")

client = Groq(
    api_key=GROQ_API_KEY
)


# ---------------------------------
# Required + valuable categories
# ---------------------------------

REQUIRED_CATEGORIES = [
    "tourist_attractions",
    "activities",
    "opening_hours",
    "local_recommendations",
    "best_places",
    "hidden_gems",
    "nature_spots",
    "temples_historical",
    "famous_food",
    "shopping_places",
    "photo_spots",
    "local_events"
]


# ---------------------------------
# Destination Agent
# ---------------------------------

def destination_agent(destination):

    # ---------------------------------
    # Check destination
    # ---------------------------------

    if not destination or not destination.strip():

        return {
            "destination": destination,
            "error": "Destination cannot be empty."
        }

    destination = destination.strip()


    # ---------------------------------
    # STEP 1: Search using Tavily
    # ---------------------------------

    try:

        search_results = search_destination(destination)

    except Exception as e:

        return {
            "destination": destination,
            "error": f"Tavily API error: {str(e)}"
        }


    if not search_results:

        return {
            "destination": destination,
            "error": "No tourism information found."
        }


    # ---------------------------------
    # STEP 2: Prepare COMPACT search information
    # ---------------------------------
    # Only send a limited amount of Tavily
    # information to Groq.
    #
    # This reduces Groq token usage.
    # ---------------------------------

    information_parts = []

    for result in search_results[:6]:

        title = result.get("title", "").strip()
        content = result.get("content", "").strip()
        url = result.get("url", "").strip()

        # Limit each Tavily result
        # to avoid sending huge content.
        content = content[:1800]

        information_parts.append(
            f"""
TITLE:
{title}

CONTENT:
{content}

SOURCE:
{url}
"""
        )

    information = "\n-------------------------\n".join(
        information_parts
    )


    # ---------------------------------
    # STEP 3: Compact Groq prompt
    # ---------------------------------

    user_prompt = f"""
Destination: {destination}

Extract useful tourism information from the search results below.

RULES:
- Return ONLY valid JSON.
- Maximum 3 items per category.
- Use ONLY the provided information.
- Do NOT invent facts.
- Do NOT guess opening hours.
- Do NOT guess event timings.
- Keep descriptions short.
- Only include information related to {destination}.
- Avoid duplicate places when possible.
- If information is unavailable, return [].

Required categories:
tourist_attractions
activities
opening_hours
local_recommendations

Additional categories:
best_places
hidden_gems
nature_spots
temples_historical
famous_food
shopping_places
photo_spots
local_events

IMPORTANT:
For famous_food, return actual local dishes/foods, not restaurant names.

For opening_hours, include timing only when explicitly available.

For local_events, include events only when explicitly supported.

SEARCH RESULTS:

{information}
"""


    # ---------------------------------
    # STEP 4: Call Groq
    # ---------------------------------

    try:

        response = client.chat.completions.create(

            model="openai/gpt-oss-20b",

            messages=[
                {
                    "role": "system",
                    "content": DESTINATION_AGENT_PROMPT
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],

            # Lower temperature = more consistent extraction
            temperature=0.1,

            # Reduced from 5000
            max_completion_tokens=2500,

            reasoning_effort="low",

            include_reasoning=False
        )

    except Exception as e:

        return {
            "destination": destination,
            "error": f"Groq API error: {str(e)}"
        }


    # ---------------------------------
    # STEP 5: Get Groq response
    # ---------------------------------

    content = response.choices[0].message.content


    if not content:

        return {
            "destination": destination,
            "error": "Groq returned an empty response."
        }


    # ---------------------------------
    # STEP 6: Clean response
    # ---------------------------------

    content = content.strip()


    # Remove Markdown JSON code block
    if content.startswith("```json"):

        content = content[7:]

    elif content.startswith("```"):

        content = content[3:]


    if content.endswith("```"):

        content = content[:-3]


    content = content.strip()


    # ---------------------------------
    # STEP 7: Convert response to JSON
    # ---------------------------------

    try:

        destination_data = json.loads(content)

    except json.JSONDecodeError:

        return {
            "destination": destination,
            "error": "Groq returned invalid JSON.",
            "raw_response": content
        }


    # ---------------------------------
    # STEP 8: Make sure destination exists
    # ---------------------------------

    destination_data["destination"] = destination


    # ---------------------------------
    # STEP 9: Make sure all categories exist
    # ---------------------------------

    for category in REQUIRED_CATEGORIES:

        if category not in destination_data:

            destination_data[category] = []

        elif not isinstance(
            destination_data[category],
            list
        ):

            destination_data[category] = []


    # ---------------------------------
    # STEP 10: Maximum 3 items per category
    # ---------------------------------

    for category in REQUIRED_CATEGORIES:

        destination_data[category] = (
            destination_data[category][:3]
        )


    # ---------------------------------
    # STEP 11: Return final result
    # ---------------------------------

    return destination_data


# ---------------------------------
# TEST THE DESTINATION AGENT
# ---------------------------------

if __name__ == "__main__":

    print("\n================================")
    print("       DESTINATION AGENT")
    print("================================")

    destination = input(
        "\nEnter destination: "
    )

    result = destination_agent(destination)

    print(
        "\n========== DESTINATION INFORMATION =========="
    )

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )
    )