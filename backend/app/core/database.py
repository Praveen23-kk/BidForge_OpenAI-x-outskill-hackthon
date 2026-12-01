from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

# SQLite connections are tied to one thread by default, but FastAPI serves a request
# from several worker threads, so that check has to be turned off for SQLite.
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    connect_args=connect_args
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def ensure_schema():
    """
    Adds columns introduced after the first release to databases that already exist.
    create_all() only creates missing tables, it never alters an existing one.
    """
    inspector = inspect(engine)
    if "proposals" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("proposals")}
        if "citations" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE proposals ADD COLUMN citations JSON"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
