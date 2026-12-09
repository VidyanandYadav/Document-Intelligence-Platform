"""
Database engine, session factory, and base model class.

SQLAlchemy is an ORM (Object-Relational Mapper). It lets you define
Python classes that map directly to database tables, and write queries
in Python instead of raw SQL.

Flow:
  1. create_engine() — creates the connection pool to MySQL
  2. SessionLocal — a factory that creates individual DB sessions
  3. Base — all ORM model classes inherit from this
  4. get_db() — a FastAPI dependency that opens a session per request
     and closes it when the request finishes (even on error)
"""

from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# --- Engine ---
# The engine manages the connection pool.
# pool_pre_ping=True: before each connection is used, SQLAlchemy sends
# a lightweight "SELECT 1" to confirm the connection is still alive.
# This prevents errors when MySQL closes idle connections.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,          # number of persistent connections in the pool
    max_overflow=20,       # extra connections allowed when pool is full
    pool_recycle=3600,     # recycle connections after 1 hour
    echo=settings.DEBUG,   # log every SQL statement in debug mode
)

# --- Session factory ---
# autocommit=False: changes are only written to the DB when you call session.commit()
# autoflush=False:  changes are not sent to the DB until commit() or an explicit flush()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# --- Base class ---
# Every ORM model class will inherit from Base.
# Base keeps a registry of all models so Alembic can discover them.
Base = declarative_base()


# --- Dependency ---
def get_db():
    """
    FastAPI dependency that provides a database session.

    Usage in an endpoint:
        @router.get("/items")
        def list_items(db: Session = Depends(get_db)):
            return db.query(Item).all()

    The try/finally block ensures the session is always closed,
    even if the endpoint raises an exception.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    """
    Utility used at startup and in health checks to verify
    the database is reachable.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False
