# Calendar Assistant

A conversational AI calendar assistant that helps users manage Google Calendar events using natural-language requests.

## Features

- **Create events:** Book an event by providing its title, date, time, and other relevant details.
- **Check events:** Look up existing calendar events and check whether a time is already occupied.
- **Cancel events:** Find and cancel an existing event.
- **Daily report:** Generate a summary of the user's events for a selected day.
- **Conversational interface:** Interact with the assistant through a Streamlit chat interface.
- **LLM-powered tool calling:** Uses Gemini through LangChain to understand requests and select the appropriate calendar tools.

## Technologies

- Python
- Google Gemini
- LangChain
- Google Calendar API
- Google OAuth 2.0
- Streamlit
- python-dotenv

## Project Structure

```text
calendarAssistant/
│
├── streamlit.py
├── agent.py
├── google_calendar.py
├── calendar_tools.py
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.10 or later
- A Google account with Google Calendar
- A Google Cloud project with the Google Calendar API enabled
- A Gemini API key

## Installation

1. Clone the repository:

   ```bash
   git clone <your-repository-url>
   cd calendarAssistant
   ```

2. Create and activate a virtual environment:

   **Windows PowerShell**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   ** macOS / Linux **
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

## Configuration

### 1. Gemini API key

Create a `.env` file in the project root and add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Make sure the environment-variable name matches the one used in `agent.py`.

### 2. Google Calendar API credentials

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a Google Cloud project.
3. Enable the **Google Calendar API**.
4. Configure the OAuth consent screen.
5. Create an OAuth client ID for a **Desktop app**.
6. Download the OAuth client JSON file and place it in the project root.
7. Rename the downloaded file to `credentials.json`.

When the application first accesses Google Calendar, complete the Google authorization flow. The application can then save an OAuth token in `token.json` for later use.

Keep `.env`, `credentials.json`, and `token.json` private.

## Run the Application

Start the Streamlit interface from the project root:

```bash
python -m streamlit run app.py
```

Streamlit will provide a local URL in the terminal. Open that URL in your browser to use the assistant.

## Example Requests

- "Schedule a meeting with the team tomorrow at 10 AM."
- "Do I have any events on Friday afternoon?"
- "Cancel my project meeting."
- "Give me a report of today's events."

The assistant's ability to process a request depends on the tools implemented in `tools/calendar_tools.py` and the permissions granted to Google Calendar.

## Security

Never upload `.env`, `credentials.json`, or `token.json` to a public repository. Add them to `.gitignore` .
