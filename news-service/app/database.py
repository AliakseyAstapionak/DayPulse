"""Подключение к БД: общий движок SQLAlchemy и фабрика асинхронных сессий."""
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import dbsettings

engine = create_async_engine(url=dbsettings.DB_URL, pool_size=10, max_overflow=5)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
