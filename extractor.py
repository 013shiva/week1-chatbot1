from dotenv import load_dotenv
load_dotenv()

import os
import json
from openai import OpenAI

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY"),
)
MODEL = "openai/gpt-oss-20b"

SYSTEM_PROMPT = (
    "Extract details from the text and reply ONLY with JSON using exactly "
    'these keys: "name", "city", "skill". '
    "If a detail is missing, use null."
)

def extract(text):
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        temperature=0,
        max_tokens=400,
        response_format={"type": "json_object"},  # delete this line if Groq rejects it
    )
    raw = response.choices[0].message.content
    return json.loads(raw)   # turns the text into a Python dictionary

tests = [
    "Hi, I'm Ravi from Pune, and I work mostly with Java.",
    "My name is Anita and I'm learning Python.",   # city is missing
]

for t in tests:
    data = extract(t)
    print(data)
    print("Name:", data["name"], "| City:", data["city"], "| Skill:", data["skill"])
    print()