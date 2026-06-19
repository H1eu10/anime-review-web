"""Content-based model (text + genre similarity)."""
import numpy as np
import pandas as pd
from . import config
import time
import gc

class ContentModel:
    """Content-based model using text embeddings and genre similarity."""

    def __init__(self):
        self.cos_cand_full = None  # (n_cands, n_full)
        self.genre_cand_full = None  # (n_cands, n_full)
        self.candidate_aids = None
        self.full_idx = None
        self.aid_to_cand_pos = None
        self.tfidf = None
        self.tsvd = None

    def build_text_embeddings(self, synopsis_df, train_anime):
        """Build text embeddings from synopses."""
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        from sklearn.preprocessing import normalize

        print("[Content Model] Building text embeddings...")
        t0 = time.time()

        syn = synopsis_df[synopsis_df['MAL_ID'].isin(train_anime)].dropna(subset=['sypnopsis'])
        syn = syn[syn['sypnopsis'].str.strip() != ''].reset_index(drop=True)
        anime_id_list = syn['MAL_ID'].tolist()
        print(f"  Anime with synopsis: {len(anime_id_list):,}")

        # TF-IDF
        self.tfidf = TfidfVectorizer(
            max_features=config.TFIDF_MAX_FEATURES,
            ngram_range=config.TFIDF_NGRAM_RANGE,
            sublinear_tf=True,
            min_df=2
        )
        X = self.tfidf.fit_transform(syn['sypnopsis'])

        # Dimensionality reduction
        n_comp = min(config.SVD_N_COMPONENTS, X.shape[1] - 1, X.shape[0] - 1)
        self.tsvd = TruncatedSVD(n_components=n_comp, random_state=config.SEED)
        emb = normalize(self.tsvd.fit_transform(X), norm='l2')
        cos_mat = cosine_similarity(emb).astype(np.float32)

        print(f"  Text embeddings: {emb.shape[1]}D | Time: {time.time()-t0:.2f}s")
        del emb, X
        gc.collect()

        return anime_id_list, cos_mat

    def build_genre_similarity(self, anime_genres, anime_id_list):
        """Build genre similarity matrix."""
        print("[Content Model] Building genre similarity...")
        t0 = time.time()

        n_anime = len(anime_id_list)
        genre_sets = [anime_genres.get(a, set()) for a in anime_id_list]
        genre_sim = np.zeros((n_anime, n_anime), dtype=np.float32)

        for i in range(n_anime):
            g1 = genre_sets[i]
            for j in range(i, n_anime):
                g2 = genre_sets[j]
                union = len(g1 | g2)
                sim = (len(g1 & g2) / union) if union > 0 else 0.0
                genre_sim[i, j] = sim
                genre_sim[j, i] = sim

        print(f"  Genre similarity matrix | Time: {time.time()-t0:.2f}s")
        return genre_sim

    def build_candidate_pool(self, cos_mat, genre_sim, train_df, anime_id_list, train_anime):
        """Build candidate pool and compute similarities."""
        print(f"[Content Model] Building candidate pool (top-{config.POOL_SIZE})...")

        # Map anime IDs to indices in full array
        valid_anime = [aid for aid in anime_id_list if aid in train_anime]
        self.full_idx = {aid: i for i, aid in enumerate(valid_anime)}
        n_full = len(valid_anime)

        # Select top-N candidates by popularity
        anime_pop = train_df.groupby('anime_id').size().to_dict()
        sorted_by_pop = sorted(valid_anime, key=lambda aid: anime_pop.get(aid, 0), reverse=True)
        self.candidate_aids = sorted_by_pop[:config.POOL_SIZE]
        cand_indices = [self.full_idx[aid] for aid in self.candidate_aids]
        self.aid_to_cand_pos = {aid: i for i, aid in enumerate(self.candidate_aids)}

        # Extract candidate similarities
        self.cos_cand_full = cos_mat[np.ix_(cand_indices, range(n_full))].astype(np.float32)
        self.genre_cand_full = genre_sim[np.ix_(cand_indices, range(n_full))].astype(np.float32)

        print(f"  Candidates: {len(self.candidate_aids)}")

    def get_content_scores(self, user_aids, user_ratings):
        """
        Compute content-based scores for a user.

        Args:
            user_aids: list of anime IDs in user history
            user_ratings: list of ratings for those anime

        Returns:
            content_scores: array of shape (n_candidates,) of float32
        """
        # Filter to high-rated anime
        pos_aids = [aid for aid, r in zip(user_aids, user_ratings)
                    if r >= config.POS_THRESH][:config.HISTORY_SIZE]

        if not pos_aids:
            return np.zeros(len(self.candidate_aids), dtype=np.float32)

        pos_idx = [self.full_idx[a] for a in pos_aids if a in self.full_idx]

        if not pos_idx:
            return np.zeros(len(self.candidate_aids), dtype=np.float32)

        # Top-K similarity pooling
        sim_t = self.cos_cand_full[:, pos_idx]
        sim_g = self.genre_cand_full[:, pos_idx]
        k = min(5, sim_t.shape[1])

        top_t = np.partition(sim_t, -k, axis=1)[:, -k:].mean(axis=1)
        top_g = np.partition(sim_g, -k, axis=1)[:, -k:].mean(axis=1)

        content_score = config.TEXT_WEIGHT * top_t + config.GENRE_WEIGHT * top_g
        return content_score.astype(np.float32)

    def save_state(self, path):
        """Save model state to npz file."""
        state = {
            'cos_cand_full': self.cos_cand_full,
            'genre_cand_full': self.genre_cand_full,
            'candidate_aids': np.array(self.candidate_aids),
            'full_idx': str(self.full_idx),
            'aid_to_cand_pos': str(self.aid_to_cand_pos),
        }
        np.savez(path, **state)
        print(f"  Content model matrices saved to {path}")

    def load_state(self, path):
        """Load model state from npz file."""
        data = np.load(path, allow_pickle=True)
        self.cos_cand_full = data['cos_cand_full'].astype(np.float32)
        self.genre_cand_full = data['genre_cand_full'].astype(np.float32)
        self.candidate_aids = data['candidate_aids'].tolist()
        self.full_idx = eval(str(data['full_idx']))
        self.aid_to_cand_pos = eval(str(data['aid_to_cand_pos']))
        print(f"  Content model matrices loaded from {path}")
