"""The tools and the agent of the Library Assistant (from Tutorial 12)."""

import logging
from typing import Annotated

import pandas as pd
from haystack.components.agents import Agent
from haystack.components.generators.chat import FallbackChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.tools import tool
from haystack_integrations.components.generators.google_genai import (
    GoogleGenAIChatGenerator,
)

logging.getLogger("haystack").setLevel(logging.ERROR)


rooms = pd.read_csv("rooms.csv")  # free discussion rooms, one row per slot


@tool
def find_free_room(
    day: Annotated[str, "Day of the week, e.g. Wednesday"],
    people: Annotated[int, "Number of people in the group"],
) -> str:
    """Find library discussion rooms that are free on a day and fit a group."""
    day = day.strip().title()  # "wednesday " -> "Wednesday"
    match = rooms[(rooms["day"] == day) & (rooms["capacity"] >= people)]
    if match.empty:
        return f"No discussion room is free on {day} for {people} people."
    lines = [f"{r.room} (fits {r.capacity}) is free {r.free_time}"
             for r in match.itertuples()]
    return "\n".join(lines)


@tool
def calculate_late_fee(
    books: Annotated[int, "Number of overdue books"],
    days_late: Annotated[int, "Number of days the books are overdue"],
) -> str:
    """Calculate the library late fee: RM0.50 per book for each day late."""
    fee = books * days_late * 0.50
    if fee > 20:
        return (f"Late fee: RM{fee:.2f}. This is more than RM20, so the "
                "student cannot borrow new books until it is paid.")
    return f"Late fee: RM{fee:.2f}."


# If one model is busy or out of free quota, the next model is tried
GEMINI_MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]
generators = [
    GoogleGenAIChatGenerator(model=m, generation_kwargs={"temperature": 0},
                             timeout=60)
    for m in GEMINI_MODELS
]
llm = FallbackChatGenerator(chat_generators=generators)

agent = Agent(
    chat_generator=llm,
    tools=[find_free_room, calculate_late_fee],
    system_prompt=(
        "You are the Sunrise University Library Assistant. "
        "Use find_free_room for discussion rooms and calculate_late_fee "
        "for late fees. Answer only from tool results. For any other "
        "question, say \"I can only help with rooms and late fees.\""
    ),
    max_agent_steps=10,
)


def ask_agent(question):
    """Run the agent on one question and return the answer and tools used."""
    result = agent.run(messages=[ChatMessage.from_user(question)])
    tools_used = [call.tool_name
                  for msg in result["messages"] for call in msg.tool_calls]
    return {"answer": result["last_message"].text, "tools_used": tools_used}
