"""SQLite database initialization for feedback tracking and analytics."""
import sqlite3
from pathlib import Path

from . import config

DB_PATH = config.BASE_DIR / "data" / "recommendations.db"

def init_database(verbose: bool = True):
    """Initialize SQLite database with feedback, ratings, and logs tables."""
    DB_PATH.parent.mkdir(exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # User interactions table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        anime_id INTEGER NOT NULL,
        action TEXT NOT NULL,  -- 'click', 'rate', 'view'
        rating REAL,           -- 1-10 if action='rate'
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Request logs table for CTR calculation
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS request_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        request_id TEXT UNIQUE,
        user_id INTEGER,
        endpoint TEXT,           -- '/recommend', '/recommend/cold-start', etc
        user_type TEXT,          -- 'known', 'new'
        parameters TEXT,         -- JSON of request params
        recommendations TEXT,    -- JSON of returned recommendations
        clicked_ids TEXT,        -- JSON of anime_ids user clicked after
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # User ratings table (for retraining)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_ratings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        anime_id INTEGER NOT NULL,
        rating REAL NOT NULL,   -- 1-10
        source TEXT,            -- 'training' (original), 'feedback' (new)
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, anime_id, source)
    )
    ''')

    # Model metadata table (for tracking retraining)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS model_metadata (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        version TEXT UNIQUE,
        train_date DATETIME,
        num_new_ratings INTEGER,
        offline_f1 REAL,        -- From offline metrics
        online_ctr REAL,        -- Computed from logs
        notes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Create indices for fast queries
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_interactions_user_anime ON user_interactions(user_id, anime_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_request_logs_user ON request_logs(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_request_logs_endpoint ON request_logs(endpoint)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_ratings_user ON user_ratings(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_ratings_source ON user_ratings(source)')

    conn.commit()
    conn.close()

    if verbose:
        print(f"Database initialized at {DB_PATH}")

if __name__ == "__main__":
    init_database()
