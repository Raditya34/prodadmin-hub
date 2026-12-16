from sqlalchemy import Column, Integer, String, Date, DateTime
from datetime import datetime
from database.connection import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    full_name = Column(String(100), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="operator")  # 'admin' atau 'operator'
    created_at = Column(DateTime, default=datetime.utcnow)

class ProductionLog(Base):
    __tablename__ = "production_logs"

    id = Column(Integer, primary_key=True, index=True)
    tanggal = Column(Date, nullable=False)
    shift = Column(String(20), nullable=False)
    line_mesin = Column(String(50), nullable=False)
    nama_produk = Column(String(100), nullable=False)
    target = Column(Integer, default=0)
    output_ok = Column(Integer, default=0)
    reject = Column(Integer, default=0)
    downtime_menit = Column(Integer, default=0)
    catatan = Column(String(255), nullable=True)
    created_by = Column(String(50), default="system")
    created_at = Column(DateTime, default=datetime.utcnow)