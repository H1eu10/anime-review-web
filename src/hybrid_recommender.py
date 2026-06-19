"""Hybrid recommendation logic."""
import numpy as np
from collections import defaultdict
from . import config

class HybridRecommender:
    """Hybrid recommender combining collaborative filtering and content-based."""

    def __init__(self, cf_model, content_model, anime_genres):
        self.cf_model = cf_model
        self.content_model = content_model
        self.anime_genres = anime_genres

        # Will be populated after training
        self.user_history = {}  # user_id -> (aids, ratings)
        self.anime_metadata = {}

    def build_user_history(self, train_df):
        """Build user history from training data."""
        print("[Hybrid] Building user history...")
        grouped = train_df.groupby('user_id')[['anime_id', 'rating']]
        for uid, group in grouped:
            aids = group['anime_id'].values.astype(int)
            ratings = group['rating'].values.astype(float)
            self.user_history[uid] = (aids, ratings)
        print(f"  User history: {len(self.user_history):,} users")

    def build_anime_metadata(self, anime_df):
        """Build anime metadata for responses."""
        print("[Hybrid] Building anime metadata...")
        for _, row in anime_df.iterrows():
            aid = row['anime_id']
            self.anime_metadata[aid] = {
                'id': aid,
                'name': row['name'],
                'genre': row['genre'],
                'type': row['type'],
                'episodes': row['episodes'],
                'rating': row['rating'],
                'members': row['members'],
            }
        print(f"  Anime metadata: {len(self.anime_metadata):,} anime")

    def recommend(self, user_id, k=10):
        """
        Generate top-K recommendations for a user.

        Args:
            user_id: the user ID (must exist in training data for CF)
            k: number of recommendations (default 10)

        Returns:
            list of (anime_id, score) tuples, sorted by score descending
        """
        # Get user history
        if user_id not in self.user_history:
            return []

        aids, ratings = self.user_history[user_id]

        # Filter out items user has already interacted with
        seen_aids = set(aids)

        # Content-based scores
        content_score = self.content_model.get_content_scores(aids, ratings)

        # CF scores for all candidates
        candidate_ids = self.content_model.candidate_aids
        cf_scores = self.cf_model.predict_batch([user_id], candidate_ids)[0]

        # Normalize scores
        def normalize_minmax(arr):
            mn = arr.min()
            mx = arr.max()
            if mx > mn:
                return (arr - mn) / (mx - mn)
            return np.zeros_like(arr, dtype=np.float32)

        norm_content = normalize_minmax(content_score)
        norm_cf = normalize_minmax(cf_scores)

        # Hybrid score
        hybrid_score = norm_content * (1 - config.CF_BETA) + norm_cf * config.CF_BETA

        # Mask seen items
        for i, aid in enumerate(candidate_ids):
            if aid in seen_aids:
                hybrid_score[i] = -1e9

        # Top-K
        top_indices = np.argsort(-hybrid_score)[:k]
        recommendations = [
            (int(candidate_ids[i]), float(hybrid_score[i]))
            for i in top_indices
            if hybrid_score[i] > -1e8
        ]

        return recommendations

    def get_anime_info(self, anime_id):
        """Get metadata for an anime."""
        return self.anime_metadata.get(anime_id)
