from datetime import datetime
from uuid import uuid4
from sqlalchemy import DateTime, ForeignKey, String, create_engine
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    sessionmaker,
)


def generate_random_string():
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class History(Base):
    __tablename__ = "history"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=generate_random_string
    )
    title: Mapped[str] = mapped_column(String)
    created_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.now())

    # relationship
    chats: Mapped[list["Chat"]] = relationship("Chat", back_populates="history")


class Chat(Base):
    __tablename__ = "chat"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=generate_random_string
    )
    history_id: Mapped[str] = mapped_column(ForeignKey("history.id"), nullable=False)
    role: Mapped[str] = mapped_column(String)
    content: Mapped[str] = mapped_column(String)
    created_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.now())

    # relationship
    history: Mapped["History"] = relationship("History", back_populates="chats")


engine = create_engine("sqlite+pysqlite:///chat_history.db")

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
