from datetime import datetime, timedelta
from typing import Optional
from zoneinfo import ZoneInfo
from langchain_core.tools import tool
from google_calendar import service
from pydantic import BaseModel, Field

TIMEZONE = "Asia/Beirut"
TZ = ZoneInfo(TIMEZONE)

class BookEventInput(BaseModel):
    title: str = Field(description="Title of the event, e.g. 'Meeting with Sara'")
    date: str = Field(description="Event date in YYYY-MM-DD format")
    start_time: str = Field(description="Start time in 24h HH:MM format")
    duration_minutes: int = Field(default=60, description="Duration in minutes")
    description: Optional[str] = Field(default=None, description="Optional event notes")
    attendees: Optional[list[str]] = Field(default=None, description="Optional attendee emails")

@tool(args_schema=BookEventInput)
def book_event(title: str, date: str, start_time: str, duration_minutes: int = 60, description: Optional[str] = None, attendees: Optional[list[str]] = None) -> str:
    """Book a new event in the user's Google Calendar."""
    try:
        start = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    except ValueError:
        return "Invalid date or time format. Use YYYY-MM-DD and HH:MM."

    end = start + timedelta(minutes=duration_minutes)

    existing = service.events().list(
        calendarId="primary",
        timeMin=start.isoformat(),
        timeMax=end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute().get("items", [])

    if existing:
        names = ", ".join(e.get("summary", "Untitled") for e in existing)
        return f"Conflict: you already have {names} at that time. Event not booked."

    body = {
        "summary": title,
        "start": {"dateTime": start.isoformat(), "timeZone": TIMEZONE},
        "end": {"dateTime": end.isoformat(), "timeZone": TIMEZONE},
    }
    if description:
        body["description"] = description
    if attendees:
        body["attendees"] = [{"email": a} for a in attendees]

    event = service.events().insert(calendarId="primary", body=body).execute()
    return f"Booked '{title}' on {date} from {start_time} for {duration_minutes} min. Event ID: {event['id']}"



class CancelEventInput(BaseModel):
    event_id: Optional[str] = Field(
        default=None, description="Exact event ID, if known. Takes priority over title/date."
    )
    title: Optional[str] = Field(
        default=None, description="Event title, or part of it, e.g. 'Sara'"
    )
    date: Optional[str] = Field(
        default=None, description="Event date in YYYY-MM-DD format (required when searching by title)"
    )
    start_time: Optional[str] = Field(
        default=None, description="Optional start time in 24h HH:MM, to choose between several events on the same day"
    )


@tool(args_schema=CancelEventInput)
def cancel_event(
    event_id: Optional[str] = None,
    title: Optional[str] = None,
    date: Optional[str] = None,
    start_time: Optional[str] = None,
) -> str:
    """Cancel (delete) an event from the user's Google Calendar, by event ID or by title and date."""

    if event_id:
        try:
            event = service.events().get(calendarId="primary", eventId=event_id).execute()
            service.events().delete(calendarId="primary", eventId=event_id).execute()
            return f"Cancelled '{event.get('summary', 'Untitled')}'."
        except Exception:
            return f"Could not find an event with ID {event_id}."

    if not (title and date):
        return "I need either an event ID, or both a title and a date to find the event."

    try:
        day_start = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=TZ)
    except ValueError:
        return "Invalid date format. Use YYYY-MM-DD."
    day_end = day_start + timedelta(days=1)

    items = service.events().list(
        calendarId="primary",
        timeMin=day_start.isoformat(),
        timeMax=day_end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute().get("items", [])

    matches = [
        e for e in items
        if title.lower() in e.get("summary", "").lower() and "dateTime" in e["start"]
    ]

    if start_time:
        matches = [
            e for e in matches
            if datetime.fromisoformat(e["start"]["dateTime"]).astimezone(TZ).strftime("%H:%M") == start_time
        ]

    if not matches:
        return f"No event matching '{title}' found on {date}."

    if len(matches) > 1:
        options = "; ".join(
            f"'{e.get('summary', 'Untitled')}' at "
            f"{datetime.fromisoformat(e['start']['dateTime']).astimezone(TZ).strftime('%H:%M')} "
            f"(ID: {e['id']})"
            for e in matches
        )
        return f"Multiple events match: {options}. Please specify the time or event ID."

    event = matches[0]
    service.events().delete(calendarId="primary", eventId=event["id"]).execute()
    return f"Cancelled '{event.get('summary', 'Untitled')}' on {date}."



class CheckEventInput(BaseModel):
    date: Optional[str] = Field(
        default=None, description="Date to check in YYYY-MM-DD format"
    )
    start_time: Optional[str] = Field(
        default=None, description="Time to check in 24h HH:MM format (requires date)"
    )
    duration_minutes: int = Field(
        default=60, description="Length of the time window to check, starting at start_time"
    )
    title: Optional[str] = Field(
        default=None, description="Event name, or part of it, to look for"
    )


def _fmt_event(e: dict) -> str:
    """Format an event as 'Title on YYYY-MM-DD from HH:MM to HH:MM'."""

    name = e.get("summary", "Untitled")
    if "dateTime" in e["start"]:
        s = datetime.fromisoformat(e["start"]["dateTime"]).astimezone(TZ)
        en = datetime.fromisoformat(e["end"]["dateTime"]).astimezone(TZ)
        return f"'{name}' on {s:%Y-%m-%d} from {s:%H:%M} to {en:%H:%M}"
    return f"'{name}' on {e['start']['date']} (all day)"


@tool(args_schema=CheckEventInput)
def check_event( date: Optional[str] = None, start_time: Optional[str] = None, duration_minutes: int = 60, title: Optional[str] = None, ) -> str:
    """Check whether the user has a meeting at a specific date and time, or find a specific event by name."""

    if not (date or title):
        return "I need a date and time or an event name to check."
    if start_time and not date:
        return "Which day should I check?"

    try:
        if date and start_time:
            win_start = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
            win_end = win_start + timedelta(minutes=duration_minutes)
        elif date:
            win_start = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=TZ)
            win_end = win_start + timedelta(days=1)
        else:
            win_start = datetime.now(TZ)
            win_end = win_start + timedelta(days=90)
    except ValueError:
        return "Invalid date or time format. Use YYYY-MM-DD and HH:MM."

    params = dict(
        calendarId="primary",
        timeMin=win_start.isoformat(),
        timeMax=win_end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    )
    if title:
        params["q"] = title  

    items = service.events().list(**params).execute().get("items", [])

    if not items:
        if date and start_time:
            return f"No meetings on {date} between {start_time} and {win_end:%H:%M}. You're free."
        if date and title:
            return f"No event matching '{title}' on {date}."
        if date:
            return f"No events on {date}."
        return f"No upcoming event matching '{title}' in the next 90 days."

    return "Found:\n" + "\n".join(f"- {_fmt_event(e)} (ID: {e['id']})" for e in items)

class DailyReportInput(BaseModel):
    date: str = Field(description="Date of the report in YYYY-MM-DD format")


@tool(args_schema=DailyReportInput)
def daily_report(date: str) -> str:
    """Get a report of all the user's events on a specific day."""
    try:
        day_start = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=TZ)
    except ValueError:
        return "Invalid date format. Use YYYY-MM-DD."
    day_end = day_start + timedelta(days=1)

    items = service.events().list(
        calendarId="primary",
        timeMin=day_start.isoformat(),
        timeMax=day_end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute().get("items", [])

    if not items:
        return f"No events on {date}. The whole day is free."

    all_day = [e for e in items if "date" in e["start"]]
    timed = [e for e in items if "dateTime" in e["start"]]

    lines = [f"Schedule for {day_start:%A, %Y-%m-%d} ({len(items)} event(s)):"]

    for e in all_day:
        lines.append(f"- All day: {e.get('summary', 'Untitled')}")

    prev_end = None
    gaps = []
    for e in timed:
        s = datetime.fromisoformat(e["start"]["dateTime"]).astimezone(TZ)
        en = datetime.fromisoformat(e["end"]["dateTime"]).astimezone(TZ)
        lines.append(f"- {s:%H:%M}-{en:%H:%M}: {e.get('summary', 'Untitled')}")

        if prev_end and s > prev_end:
            gaps.append(f"{prev_end:%H:%M}-{s:%H:%M}")
        prev_end = max(prev_end, en) if prev_end else en

    if gaps:
        lines.append("Free gaps between meetings: " + ", ".join(gaps))

    return "\n".join(lines)