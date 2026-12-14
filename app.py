import os
import time
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


# ---- Tools ----
def get_course_price(course_name: str) -> str:
    """Get the price of a course at Al-Noor Academy.
    Courses: Python, AI Engineering, Web Development."""
    prices = {
        "python": 15000,
        "ai engineering": 40000,
        "web development": 25000,
    }
    key = course_name.lower()
    if key in prices:
        return f"{prices[key]} rupees"
    return "Course not found"


def divide(a: float, b: float) -> float:
    """Divide number a by number b."""
    return a / b


def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


# ---- The web page ----
st.title("🎓 Al-Noor Academy Assistant")
st.write("Ask me about courses, prices, and installments!")

# Create the chat ONCE and keep it (the "notebook")
if "chat" not in st.session_state:
    st.session_state.chat = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction="You are a helpful assistant for Al-Noor Academy. "
                               "Always use tools for prices and math. Never guess.",
            tools=[get_course_price, divide, multiply],
        ),
    )
    st.session_state.messages = []

# Show the old messages
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["text"])

# The chat box at the bottom
question = st.chat_input("Type your question here...")

if question:
    # Show the user's message
    st.session_state.messages.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.write(question)

    # Get the AI's answer, retrying if Google is busy
    with st.chat_message("assistant"):
        answer = None
        with st.spinner("Thinking..."):
            for attempt in range(3):          # try up to 3 times
                try:
                    response = st.session_state.chat.send_message(question)
                    answer = response.text
                    break                     # it worked, stop trying
                except Exception:
                    time.sleep(3)             # wait 3 seconds, then try again

        if answer is None:
            answer = "Sorry, the AI service is busy right now. Please try again in a minute."

        st.write(answer)

    st.session_state.messages.append({"role": "assistant", "text": answer})

#https://ai-academy-assistant-imp017.streamlit.app/