\# Al-Noor Academy Assistant



\*\*Live demo:\*\* https://ai-academy-assistant-imp017.streamlit.app



An AI agent built with Gemini and Streamlit.

It answers questions about courses and uses tools to look up prices and do math.



\## Features

\- Remembers the conversation

\- Uses tools to look up course prices and do calculations

\- Retries automatically when the AI service is busy

\- API key kept out of the code with environment variables



\## Run it locally

1\. `pip install -r requirements.txt`

2\. Create a `.env` file with `GEMINI\_API\_KEY=your-key`

3\. `python -m streamlit run app.py`

