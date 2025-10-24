from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
import uvicorn
from dotenv import load_dotenv
import os
from google import genai
from sse_starlette.sse import EventSourceResponse
from models import Base, History, Chat, engine
from fastapi import Depends
from sqlalchemy.orm import Session
from models import get_db

load_dotenv()
API_KEY = os.getenv("API_KEY")

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# initialize database
Base.metadata.create_all(engine)


@app.get("/chat")
async def chat_endpoint(id: str, message: str, db: Session = Depends(get_db)):
    chat_history = []
    history = db.query(History).filter(History.id == id).first()
    if history:
        chats = (
            db.query(Chat)
            .where(Chat.history_id == history.id)
            .order_by(Chat.created_date.asc())
            .all()
        )
        for chat in chats:
            chat_history.append(
                {
                    "role": chat.role if chat.role == "user" else "model",
                    "parts": [{"text": chat.content}],
                }
            )
    else:
        history = History(id=id, title=message[:50])
        db.add(history)

    def event_stream():
        client = genai.Client(api_key=API_KEY)
        chat = client.chats.create(
            model="gemini-2.5-flash",
            history=chat_history if len(chat_history) > 1 else None,
        )
        new_chat = Chat(
            history=history,
            role="user",
            content=message,
            created_date=datetime.now(),
        )
        db.add(new_chat)
        bot_message_content = ""
        for chunk in chat.send_message_stream(message):
            if chunk.text:
                bot_message_content += chunk.text
            yield chunk.text
        new_bot_chat = Chat(
            history=history,
            role="bot",
            content=bot_message_content,
            created_date=datetime.now(),
        )
        db.add(new_bot_chat)
        db.commit()

    return EventSourceResponse(event_stream())


@app.get("/", response_class=HTMLResponse)
async def read_home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})


@app.get("/history/")
async def history(db: Session = Depends(get_db)):
    chat_history = db.query(History).order_by(History.created_date.desc())
    return JSONResponse(
        [
            {
                "id": item.id,
                "title": item.title,
                "created_date": item.created_date.strftime("%Y-%m-%d %H:%M:%S"),
            }
            for item in chat_history
        ]
    )


@app.get("/chat-by-history-id/{history_id}")
async def chat_by_history_id(history_id: str, db: Session = Depends(get_db)):
    history = db.query(History).filter(History.id == history_id).first()
    if history is None:
        return JSONResponse({"error": "Chat not found"}, status_code=404)
    histories = (
        db.query(Chat)
        .where(Chat.history_id == history.id)
        .order_by(Chat.created_date.asc())
        .all()
    )

    return JSONResponse(
        [
            {
                "role": history.role,
                "content": history.content,
            }
            for history in histories
        ],
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
