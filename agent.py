from datetime import datetime
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from calendar_tools import book_event, cancel_event, check_event, daily_report

load_dotenv()  

tools = [book_event, cancel_event, check_event, daily_report]
tools_by_name = {t.name: t for t in tools}

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")
llm_with_tools = llm.bind_tools(tools)

today = datetime.now().strftime("%A, %Y-%m-%d")
messages = [
    SystemMessage(
        content=f"You are a calendar assistant. Today is {today}. "
        "The timezone is Asia/Beirut. Use the tools to manage the user's Google Calendar."
    )
]

def chat(user_input: str) -> str:
    messages.append(HumanMessage(content=user_input))

    while True:
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            return response.text

        for call in response.tool_calls:
            result = tools_by_name[call["name"]].invoke(call["args"])
            messages.append(ToolMessage(content=result, tool_call_id=call["id"]))
