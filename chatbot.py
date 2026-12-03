from dotenv import load_dotenv
load_dotenv()

import os
import time
import mysql.connector
from openai import OpenAI, RateLimitError, APIConnectionError, InternalServerError

# ---------- Settings ----------
MODEL = "openai/gpt-oss-20b"
USE_SQL = True

SYSTEM_PROMPT = (
    "You are a friendly AI tutor. Answer in one or two short sentences, "
    "with no lists, no headings, and no long explanations."
)

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY"),
)

conn = None
conversation_id = None

# ---------- MySQL helpers ----------
def save_message(role, content, tokens=None):
    if conn is None:
        return
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO messages (conversation_id, role, content, tokens) "
        "VALUES (%s, %s, %s, %s)",
        (conversation_id, role, content, tokens),
    )
    conn.commit()
    cur.close()

def set_title(text):
    if conn is None:
        return
    cur = conn.cursor()
    cur.execute(
        "UPDATE conversations SET title = %s WHERE id = %s",
        (text[:50], conversation_id),
    )
    conn.commit()
    cur.close()

def load_history(conv_id, keep=10):
    cur = conn.cursor()
    cur.execute(
        "SELECT role, content FROM ("
        "  SELECT id, role, content FROM messages "
        "  WHERE conversation_id = %s AND role IN ('user','assistant') "
        "  ORDER BY id DESC LIMIT %s"
        ") t ORDER BY id",
        (conv_id, keep),
    )
    rows = cur.fetchall()
    cur.close()
    return [{"role": r, "content": c} for r, c in rows]

# ---------- History trimming ----------
def trim_history(history, keep=10):
    return [history[0]] + history[1:][-keep:]

# ---------- Model call with retry ----------
def ask_model(messages):
    for attempt in range(1, 4):   # up to 3 tries
        try:
            return client.chat.completions.create(
                model=MODEL,
                messages=messages,
                max_tokens=400,
            )
        except (RateLimitError, APIConnectionError, InternalServerError):
            wait = 3 * attempt    # 3s, then 6s, then 9s
            print(f"Busy or offline (try {attempt}/3). Waiting {wait}s...")
            time.sleep(wait)
    raise RuntimeError("Still failing after 3 tries. Try again later.")

# ---------- Start: new or resumed conversation ----------
resumed = []

if USE_SQL:
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
    )
    choice = input("Resume conversation number (press Enter for a new one): ").strip()
    if choice.isdigit():
        conversation_id = int(choice)
        resumed = load_history(conversation_id)
        print(f"Loaded {len(resumed)} old messages.")
    else:
        cur = conn.cursor()
        cur.execute("INSERT INTO conversations (title) VALUES (%s)", ("New chat",))
        conn.commit()
        conversation_id = cur.lastrowid
        cur.close()

# ---------- Chat loop ----------
history = [{"role": "system", "content": SYSTEM_PROMPT}] + resumed
first_message = not resumed
print(f"Chatbot ready (conversation {conversation_id}). Type 'quit' to exit.")

while True:
    user_text = input("\nYou: ").strip()
    if user_text.lower() in ("quit", "exit"):
        break
    if not user_text:
        continue

    history.append({"role": "user", "content": user_text})

    try:
        response = ask_model(trim_history(history))
    except Exception as e:
        print("Error:", e)
        history.pop()   # remove the failed message so you can retry
        continue

    reply = response.choices[0].message.content or "(no reply)"
    print("Bot:", reply)
    history.append({"role": "assistant", "content": reply})

    save_message("user", user_text, response.usage.prompt_tokens)
    save_message("assistant", reply, response.usage.completion_tokens)

    if first_message:
        set_title(user_text)
        first_message = False

    print(f"[input tokens: {response.usage.prompt_tokens}, "
          f"output tokens: {response.usage.completion_tokens}]")

if conn:
    conn.close()