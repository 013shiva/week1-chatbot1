from dotenv import load_dotenv
load_dotenv()

import os
from openai import OpenAI

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY"),
)
MODEL = "openai/gpt-oss-20b"

messages = [
    {"role": "system", "content": "Classify the sentiment as Positive, Negative, or Neutral. Reply with one word only."},
   
    # the real question
    {"role": "user", "content": "The delivery was late again."},
]

response = client.chat.completions.create(
    model=MODEL,
    messages=messages,
    temperature=0,
    max_tokens=300,
)

print(response.choices[0].message.content)