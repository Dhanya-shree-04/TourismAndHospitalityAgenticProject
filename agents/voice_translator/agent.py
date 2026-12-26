import os

from dotenv import load_dotenv
from groq import Groq

from .prompts import VOICE_TRANSLATOR_PROMPT


load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


def translate_text(text, target_language):

    response = client.chat.completions.create(

        model="openai/gpt-oss-20b",

        messages=[
            {
                "role": "system",
                "content": VOICE_TRANSLATOR_PROMPT
            },
            {
                "role": "user",
                "content": f"""
Translate this text into {target_language}:

{text}
"""
            }
        ],

        temperature=0.2,
        max_completion_tokens=300,
        reasoning_effort="low",
        include_reasoning=False
    )

    return response.choices[0].message.content.strip()


def voice_translator_agent():

    from .tools import speech_to_text, text_to_speech

    print("\n================================")
    print("     VOICE TRANSLATOR AGENT")
    print("================================")

    # 🎤 Speech-to-Text
    text = speech_to_text()

    if not text:

        print("\n❌ Could not understand the voice.")
        return

    print("\n📝 Recognized Text:")
    print(text)

    # 🌐 Target language
    target_language = input(
        "\nEnter target language (example: Tamil, Hindi, English): "
    )

    # 🤖 Translation
    translated_text = translate_text(
        text,
        target_language
    )

    print("\n🌐 Translated Text:")
    print(translated_text)

    # 🔊 Voice Output
    language_codes = {
        "english": "en",
        "tamil": "ta",
        "hindi": "hi",
        "malayalam": "ml",
        "telugu": "te",
        "kannada": "kn",
        "french": "fr",
        "spanish": "es",
        "german": "de",
        "italian": "it",
        "indonesian": "id"
    }

    language_code = language_codes.get(
        target_language.lower()
    )

    if not language_code:

        print("\n⚠️ Voice output is not available for this language.")
        return

    audio_file = text_to_speech(
        translated_text,
        language_code
    )

    print("\n🔊 Voice output generated!")
    print(f"Audio file: {audio_file}")


if __name__ == "__main__":

    voice_translator_agent()