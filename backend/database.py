import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import declarative_base
from dotenv import load_dotenv 
import asyncpg
from datetime import datetime

Base = declarative_base()
load_dotenv()
# Dependency function
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
# 1. Grab your environment URL safely
raw_url = os.getenv("DATABASE_URL")

# 2. Make sure it explicitly converts the engine prefix and uses the cloud host
if raw_url:
    if raw_url.startswith("postgres://"):
        DATABASE_URL = raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif raw_url.startswith("postgresql://"):
        DATABASE_URL = raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    else:
        DATABASE_URL = raw_url
else:
    # 3. CRITICAL FALLBACK: Force it to default to db.pxxl.pro instead of localhost!
    db_user = os.getenv("DB_USER", "postgres")
    db_pass = os.getenv("DB_PASSWORD", "")
    db_host = os.getenv("DB_HOST", "localhost")
    db_name = os.getenv("DB_NAME", "MERP_OSHS")
    db_port = os.getenv("DB_PORT", "5432")
    DATABASE_URL = f"postgresql+psycopg2://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"

# 4. Spin up the engine
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

async def get_user_by_id(user_id: str):
    """
    Get user by ID from database
    """
    conn = None
    try:
        # If you have a global pool
        from main import pool
        async with pool.acquire() as conn:
            user = await conn.fetchrow(
                "SELECT * FROM users WHERE user_id = $1",
                user_id
            )
            return dict(user) if user else None
    except Exception as e:
        print(f"Error getting user by ID: {e}")
        return None
    finally:
        if conn and not hasattr(conn, 'pool'):
            await conn.close()

async def update_user_password(user_id: str, hashed_password: str):
    """
    Update user's password in database
    """
    conn = None
    try:
        from main import pool
        async with pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE users 
                SET hashed_password = $1, 
                    updated_at = $2 
                WHERE user_id = $3
                """,
                hashed_password,
                datetime.utcnow(),
                user_id
            )
            return True
    except Exception as e:
        print(f"Error updating user password: {e}")
        return False
    finally:
        if conn and not hasattr(conn, 'pool'):
            await conn.close()