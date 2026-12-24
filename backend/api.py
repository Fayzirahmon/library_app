"""The FastAPI endpoint of the Library Assistant (from Tutorial 12)."""

from fastapi import FastAPI
from pydantic import BaseModel

from agent import ask_agent

app = FastAPI(title="Sunrise Library Assistant API")


class Question(BaseModel):  # request body, e.g. {"text": "..."}
    text: str


class Answer(BaseModel):  # response body
    answer: str
    tools_used: list[str]


@app.get("/health")
def health():
    return {"status": "ok"}  # a quick check that the server is running


@app.post("/ask", response_model=Answer)
def ask(question: Question):
    return ask_agent(question.text)  # run the agent and return its answer
