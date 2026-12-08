
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY was not found. Check your .env file."
    )

client = Groq(api_key=GROQ_API_KEY)


def generate_response(messages, temperature=0.2, json_mode=False):
    """
    Send messages to Groq and return the model's response.
    Set json_mode=True when you need structured JSON output.
    """

    request = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": temperature,
    }

    if json_mode:
        request["response_format"] = {"type": "json_object"}

    response = client.chat.completions.create(**request)

    return response.choices[0].message.content
