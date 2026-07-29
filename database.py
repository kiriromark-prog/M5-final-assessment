import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_URL = os.environ.get(
    'DATABASE_URL', 
    f"sqlite:///{os.path.join(BASE_DIR, 'casevault.db')}"
)

# Standard SQLAlchemy Engine
engine = create_engine(DATABASE_URL, echo=False)

# Session factory
SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))

# Base class for ORM models
Base = declarative_base()

def get_db():
    """Returns a fresh database session context."""
    return SessionLocal()