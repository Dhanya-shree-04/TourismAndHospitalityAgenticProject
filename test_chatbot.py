
import json
from agents.chatbot.agent import chatbot_agent


def main():

    print("\n========================================")
    print("       TRAVEL CHATBOT TEST")
    print("========================================")

    trip_data = {}

    print("\nChatbot: Tell me about your trip.")

    while True:

        user_message = input("\nYou: ").strip()

        if not user_message:
            print("Chatbot: Please tell me something about your trip.")
            continue

        result = chatbot_agent(user_message, trip_data)

        # Update stored trip information
        trip_data = result["trip_data"]

        # -----------------------------------------
        # COLLECTING INFORMATION
        # -----------------------------------------
        if result["status"] == "collecting":

            print(f"\nChatbot: {result['message']}")

        # -----------------------------------------
        # ALL INFORMATION COLLECTED
        # -----------------------------------------
        elif result["status"] == "complete":

            print("\nChatbot: Great! I have all the information needed for your trip.")

            print("\n========================================")
            print("        TRIP INFORMATION COLLECTED")
            print("========================================")

            print(json.dumps(
                trip_data,
                indent=4,
                ensure_ascii=False
            ))

            print("\n========================================")
            print("          CHATBOT TEST COMPLETE")
            print("========================================")

            break


if __name__ == "__main__":
    main()

