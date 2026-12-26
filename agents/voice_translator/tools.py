import speech_recognition as sr
from gtts import gTTS


def speech_to_text():

    recognizer = sr.Recognizer()

    with sr.Microphone() as source:

        print("\n🎤 Speak now...")

        recognizer.adjust_for_ambient_noise(source, duration=1)

        audio = recognizer.listen(source)

    try:

        text = recognizer.recognize_google(audio)

        return text

    except sr.UnknownValueError:

        return None

    except sr.RequestError:

        return None


def text_to_speech(text, language="en"):

    tts = gTTS(
        text=text,
        lang=language
    )

    filename = "voice_output.mp3"

    tts.save(filename)

    return filename