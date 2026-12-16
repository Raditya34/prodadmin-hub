import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

# Jika DATABASE_URL belum diisi di .env, otomatis pakai database lokal SQLite
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./prodadmin.db")

# Khusus SQLite butuh check_same_thread=False untuk Streamlit
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def init_db():
    """Membuat tabel di database jika belum ada."""
    from database import models
    Base.metadata.create_all(bind=engine)