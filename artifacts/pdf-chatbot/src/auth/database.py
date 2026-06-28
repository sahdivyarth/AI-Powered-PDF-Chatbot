"""
Database setup and user management using SQLAlchemy + SQLite.
Handles user accounts, sessions, and chat history persistence.
"""

import os
import bcrypt
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# ── Database path ──────────────────────────────────────────────────────────────
DB_DIR = os.path.join(os.path.dirname(__file__), "../../data")
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "chatbot.db")
DATABASE_URL = f"sqlite:///{os.path.abspath(DB_PATH)}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ── Models ─────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    chats = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    stats = relationship("UserStats", back_populates="user", uselist=False, cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    page_count = Column(Integer, default=0)
    file_size = Column(Float, default=0.0)  # bytes
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="documents")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    sources = Column(Text, nullable=True)       # JSON-serialised list of page refs
    confidence = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="chats")


class UserStats(Base):
    __tablename__ = "user_stats"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    total_pdfs = Column(Integer, default=0)
    total_pages = Column(Integer, default=0)
    questions_asked = Column(Integer, default=0)
    storage_used = Column(Float, default=0.0)  # bytes

    user = relationship("User", back_populates="stats")


# ── Initialise tables ──────────────────────────────────────────────────────────

def init_db():
    Base.metadata.create_all(bind=engine)


# ── Auth helpers ───────────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_user(username: str, email: str, password: str):
    db = SessionLocal()
    try:
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        db.add(user)
        db.flush()
        stats = UserStats(user_id=user.id)
        db.add(stats)
        db.commit()
        db.refresh(user)
        return user, None
    except Exception as e:
        db.rollback()
        return None, str(e)
    finally:
        db.close()


def get_user_by_username(username: str):
    db = SessionLocal()
    try:
        return db.query(User).filter(User.username == username).first()
    finally:
        db.close()


def get_user_by_email(email: str):
    db = SessionLocal()
    try:
        return db.query(User).filter(User.email == email).first()
    finally:
        db.close()


def authenticate_user(username: str, password: str):
    user = get_user_by_username(username)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


# ── Document helpers ───────────────────────────────────────────────────────────

def save_document(user_id: int, filename: str, page_count: int, file_size: float):
    db = SessionLocal()
    try:
        doc = Document(user_id=user_id, filename=filename, page_count=page_count, file_size=file_size)
        db.add(doc)
        stats = db.query(UserStats).filter(UserStats.user_id == user_id).first()
        if stats:
            stats.total_pdfs += 1
            stats.total_pages += page_count
            stats.storage_used += file_size
        db.commit()
    finally:
        db.close()


def get_user_documents(user_id: int):
    db = SessionLocal()
    try:
        return db.query(Document).filter(Document.user_id == user_id).all()
    finally:
        db.close()


# ── Chat history helpers ───────────────────────────────────────────────────────

def save_chat_message(user_id: int, session_id: str, role: str, content: str,
                      sources: str = None, confidence: float = None):
    db = SessionLocal()
    try:
        msg = ChatMessage(
            user_id=user_id, session_id=session_id,
            role=role, content=content, sources=sources, confidence=confidence,
        )
        db.add(msg)
        if role == "user":
            stats = db.query(UserStats).filter(UserStats.user_id == user_id).first()
            if stats:
                stats.questions_asked += 1
        db.commit()
    finally:
        db.close()


def get_chat_history(user_id: int, session_id: str):
    db = SessionLocal()
    try:
        return (db.query(ChatMessage)
                .filter(ChatMessage.user_id == user_id, ChatMessage.session_id == session_id)
                .order_by(ChatMessage.created_at)
                .all())
    finally:
        db.close()


def get_user_stats(user_id: int):
    db = SessionLocal()
    try:
        return db.query(UserStats).filter(UserStats.user_id == user_id).first()
    finally:
        db.close()
