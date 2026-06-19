"""Data loading and preprocessing module."""
import pandas as pd
import numpy as np
from collections import defaultdict
from sklearn.model_selection import train_test_split
from . import config

def load_datasets():
    """Load anime, rating, and synopsis datasets."""
    anime_df = pd.read_csv(config.ANIME_CSV)
    rating_df = pd.read_csv(config.RATING_CSV)
    synopsis_df = pd.read_csv(config.SYNOPSIS_CSV)
    return anime_df, rating_df, synopsis_df

def extract_genres(anime_df):
    """Extract genres for each anime."""
    anime_genres = {}
    for _, row in anime_df.iterrows():
        g = row['genre']
        genres = [x.strip() for x in g.split(',')] if isinstance(g, str) else []
        anime_genres[row['anime_id']] = set(genres)
    return anime_genres

def filter_data(rating_df, anime_genres):
    """Filter users and anime by minimum engagement thresholds."""
    df = rating_df[rating_df['rating'] != -1].copy()

    # Filter users with at least MIN_USER_RATINGS ratings
    active_users = df['user_id'].value_counts()
    active_users = active_users[active_users >= config.MIN_USER_RATINGS].index
    df = df[df['user_id'].isin(active_users)]

    # Filter anime with at least MIN_ANIME_RATINGS ratings
    popular_anime = df['anime_id'].value_counts()
    popular_anime = popular_anime[popular_anime >= config.MIN_ANIME_RATINGS].index
    df = df[df['anime_id'].isin(popular_anime)]

    return df, set(active_users), set(popular_anime)

def split_train_test(df, test_size=0.20):
    """Split data into train and test sets."""
    train_df, test_df = train_test_split(
        df, test_size=test_size, random_state=config.SEED
    )

    train_users = set(train_df['user_id'])
    train_anime = set(train_df['anime_id'])

    # Ensure test set contains only users and anime from training set
    test_df = test_df[
        test_df['user_id'].isin(train_users) &
        test_df['anime_id'].isin(train_anime)
    ]

    return train_df, test_df, train_users, train_anime

def get_relevant_items(test_df):
    """Build mapping of user_id -> set of relevant anime_ids (rating >= THRESH)."""
    user_relevant = defaultdict(set)
    for _, row in test_df.iterrows():
        if row['rating'] >= config.THRESH:
            user_relevant[row['user_id']].add(row['anime_id'])

    # Filter to users with at least 2 relevant items
    users_with_rel = [u for u in user_relevant if len(user_relevant[u]) >= 2]

    return user_relevant, users_with_rel

def prepare_data():
    """
    Main data preparation pipeline.
    Returns: (train_df, test_df, anime_genres, user_relevant, users_with_rel,
              train_users, train_anime, synopsis_df)
    """
    print("[Data Loading] Loading datasets...")
    anime_df, rating_df, synopsis_df = load_datasets()
    print(f"  anime.csv: {len(anime_df):,} | rating.csv: {len(rating_df):,} | synopsis: {len(synopsis_df):,}")

    print("[Data Processing] Extracting genres and filtering...")
    anime_genres = extract_genres(anime_df)
    df, active_users, popular_anime = filter_data(rating_df, anime_genres)
    print(f"  After filtering: {len(df):,} records | {len(active_users):,} users | {len(popular_anime):,} anime")

    print("[Data Splitting] Splitting train/test...")
    train_df, test_df, train_users, train_anime = split_train_test(df)
    print(f"  Train: {len(train_df):,} | Test: {len(test_df):,}")

    print("[Data Preparation] Computing relevant items...")
    user_relevant, users_with_rel = get_relevant_items(test_df)
    print(f"  Users with >=2 relevant items: {len(users_with_rel):,}")

    return (train_df, test_df, anime_genres, user_relevant, users_with_rel,
            train_users, train_anime, synopsis_df)
