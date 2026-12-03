
import os
from dotenv import load_dotenv
from openai import OpenAI
from database import get_connection

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY missing. Check your .env file.")

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=api_key
)

# Create a conversation in MySQL
def create_conversation():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO conversations (title) VALUES (%s)",
        ("Chat session",)
    )

    conversation_id = cursor.lastrowid

    conn.commit()
    cursor.close()
    conn.close()

    return conversation_id


# Save messages in MySQL
def save_message(conversation_id, role, content):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """INSERT INTO messages (conversation_id, role, content)
           VALUES (%s, %s, %s)""",
        (conversation_id, role, content)
    )

    conn.commit()
    cursor.close()
    conn.close()


conversation_id = create_conversation()

messages = [
    {
        "role": "system",
        "content": "You are a helpful AI assistant. Give clear and simple answers."
    }
]

print("\nAI Chatbot with MySQL Memory Started!")
print("Type 'exit' to quit.\n")

while True:
    user_input = input("You: ").strip()

    if user_input.lower() == "exit":
        print("Chatbot: Goodbye!")
        break

    if not user_input:
        continue

    messages.append({"role": "user", "content": user_input})
    save_message(conversation_id, "user", user_input)

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=messages,
            temperature=0.7
        )

        ai_reply = response.choices[0].message.content

        messages.append({"role": "assistant", "content": ai_reply})
        save_message(conversation_id, "assistant", ai_reply)

        print("\nAI:", ai_reply, "\n")

    except Exception as e:
        print("Error:", e)
