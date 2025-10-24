from typing import Literal
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uvicorn
from dotenv import load_dotenv
import os
from google import genai
from sse_starlette.sse import EventSourceResponse

load_dotenv()
API_KEY = os.getenv("API_KEY")

app = FastAPI()
templates = Jinja2Templates(directory="templates")


class ChatHistory(BaseModel):
    class ChatMessage(BaseModel):
        role: Literal["user", "bot"]
        content: str

    chat_history: list[ChatMessage]


@app.get("/chat")
async def chat_endpoint(chat_request: str):
    chat_history = ChatHistory.model_validate_json(chat_request).chat_history

    def event_stream():
        client = genai.Client(api_key=API_KEY)
        chat = client.chats.create(
            model="gemini-2.5-flash",
            history=[
                {
                    "role": msg.role if msg.role == "user" else "model",
                    "parts": [{"text": msg.content}],
                }
                for msg in chat_history[:-1]
            ]
            if len(chat_history) > 1
            else None,
        )

        for chunk in chat.send_message_stream(chat_history[-1].content):
            yield chunk.text

    return EventSourceResponse(event_stream())


@app.get("/", response_class=HTMLResponse)
async def read_home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
