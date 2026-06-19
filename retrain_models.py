"""Script to retrain models with new user feedback."""
import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime

from src import config
from src.cf_model import CFModel
from src.analytics import AnalyticsCalculator
from src.database import init_database

DB_PATH = config.BASE_DIR / "data" / "recommendations.db"

def load_new_ratings():
    """Load ratings from user feedback."""
    init_database()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('''
    SELECT user_id, anime_id, rating
    FROM user_ratings
    WHERE source = 'feedback'
    ''')

    ratings = []
    for row in cursor.fetchall():
        ratings.append({
            'user_id': row[0],
            'anime_id': row[1],
            'rating': row[2],
        })

    conn.close()
    return pd.DataFrame(ratings) if ratings else pd.DataFrame()

def retrain_models():
    """
    Retrain CF and content models with new user feedback.

    1. Load original training data
    2. Add new ratings from user interactions
    3. Retrain SVD model
    4. Keep content model (text/genre don't change)
    5. Serialize updated models
    6. Log retraining metadata
    """
    print("="*70)
    print("  MODEL RETRAINING PIPELINE")
    print("="*70)

    # Load original training data
    print("\n[1/5] Loading original training data...")
    import sys
    sys.path.insert(0, '.')
    from src.data_loader import prepare_data

    train_df, test_df, anime_genres, user_relevant, users_with_rel, train_users, train_anime, synopsis_df = prepare_data()
    print(f"  Original training data: {len(train_df):,} ratings")

    # Load new ratings from feedback
    print("\n[2/5] Loading new ratings from user feedback...")
    new_ratings_df = load_new_ratings()

    if len(new_ratings_df) == 0:
        print("  No new ratings found. Skipping retraining.")
        return

    print(f"  New ratings from feedback: {len(new_ratings_df):,}")

    # Combine original + new ratings
    print("\n[3/5] Combining original and new ratings...")
    combined_df = pd.concat([
        train_df[['user_id', 'anime_id', 'rating']],
        new_ratings_df[['user_id', 'anime_id', 'rating']]
    ]).drop_duplicates(subset=['user_id', 'anime_id'], keep='last')

    print(f"  Combined training data: {len(combined_df):,} ratings")
    new_count = len(combined_df) - len(train_df)
    print(f"  New ratings added: {new_count:,}")

    # Retrain CF model
    print("\n[4/5] Retraining SVD model...")
    cf_model = CFModel()
    cf_model.train(combined_df)

    # Save updated models
    print("\n[5/5] Serializing updated models...")
    cf_model.save_state(config.SVD_MODEL_PATH)

    # Log retraining
    print("\n[Analytics] Computing metrics...")
    online_ctr = AnalyticsCalculator.calculate_ctr(days=30)
    offline_f1 = 0.1044  # From КНИР 1

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    version = datetime.now().strftime("%Y%m%d_%H%M%S")
    cursor.execute('''
    INSERT INTO model_metadata
    (version, train_date, num_new_ratings, offline_f1, online_ctr, notes)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        version,
        datetime.now(),
        new_count,
        offline_f1,
        online_ctr,
        f"Retrained with {new_count} new ratings from user feedback",
    ))
    conn.commit()
    conn.close()

    print("\n" + "="*70)
    print(f"  RETRAINING COMPLETE")
    print("="*70)
    print(f"\nRetraining Summary:")
    print(f"  Version: {version}")
    print(f"  New ratings added: {new_count:,}")
    print(f"  Total ratings: {len(combined_df):,}")
    print(f"  Offline F1 (КНИР 1): {offline_f1:.4f}")
    print(f"  Online CTR (30d): {online_ctr:.2%}")
    print(f"  Models saved to: {config.MODELS_DIR}/")
    print("="*70)

if __name__ == "__main__":
    retrain_models()
