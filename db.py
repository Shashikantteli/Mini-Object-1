from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
import os

# Use /tmp for database on Vercel (serverless), otherwise use local directory
# Vercel's filesystem is read-only except for /tmp
# Note: SQLite on serverless has limitations - consider PostgreSQL for production
if os.path.exists("/tmp"):
    DB_PATH = "/tmp/data.db"
else:
    DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)
Base = declarative_base()


def init_db():
    from models import Transaction, User, UploadHistory  # noqa: F401
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Migrate existing database
    with engine.begin() as conn:
        try:
            # Check if user_id column exists in transactions table
            result = conn.execute(text("PRAGMA table_info(transactions)"))
            columns = [row[1] for row in result]
            
            if 'user_id' not in columns:
                print("Migrating database: adding user_id column to transactions...")
                conn.execute(text("ALTER TABLE transactions ADD COLUMN user_id INTEGER"))
                print("Migration completed: user_id column added to transactions")
        except Exception as e:
            print(f"Migration check (transactions): {e}")
        
        # Migrate users table - add new columns if they don't exist
        try:
            result = conn.execute(text("PRAGMA table_info(users)"))
            user_columns = [row[1] for row in result]
            
            new_columns = {
                'email': 'VARCHAR(255)',
                'full_name': 'VARCHAR(255)',
                'phone': 'VARCHAR(50)',
                'gender': 'VARCHAR(20)',
                'created_at': 'DATETIME',
                'updated_at': 'DATETIME'
            }
            
            for col_name, col_type in new_columns.items():
                if col_name not in user_columns:
                    print(f"Migrating database: adding {col_name} column to users...")
                    # SQLite doesn't support adding NOT NULL columns with defaults easily
                    # So we add them as nullable first
                    if col_name in ['created_at', 'updated_at']:
                        conn.execute(text(f"ALTER TABLE users ADD COLUMN {col_name} DATETIME"))
                    else:
                        conn.execute(text(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}"))
                    print(f"Migration completed: {col_name} column added to users")
        except Exception as e:
            print(f"Migration check (users): {e}")
        
        # Ensure upload_history table exists (should be created by create_all, but double-check)
        try:
            conn.execute(text("SELECT 1 FROM upload_history LIMIT 1"))
        except Exception:
            # Table doesn't exist, create_all should have created it
            print("Note: upload_history table will be created if needed")
            pass


def get_session():
    return SessionLocal()


