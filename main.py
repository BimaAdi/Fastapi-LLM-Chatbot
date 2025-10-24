from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uvicorn
from dotenv import load_dotenv
import os
from google import genai

load_dotenv()
API_KEY = os.getenv("API_KEY")

app = FastAPI()
templates = Jinja2Templates(directory="templates")


class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
async def chat_endpoint(chat_request: ChatRequest):
    client = genai.Client(api_key=API_KEY)
    chat = client.chats.create(
        model="gemini-2.5-flash",
    )
    response = chat.send_message(chat_request.message)
    return response.text


@app.get("/", response_class=HTMLResponse)
async def read_home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
