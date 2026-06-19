"""Collaborative Filtering model (SVD) training and prediction."""
import numpy as np
import pandas as pd
from . import config

class CFModel:
    """Collaborative Filtering model using SVD."""

    def __init__(self):
        self.svd = None
        self.pu = None
        self.qi = None
        self.bu = None
        self.bi = None
        self.mu = None
        self.uid_map = None
        self.iid_map = None

    def train(self, train_df):
        """Train SVD model using custom Numpy SGD (no scikit-surprise dependency)."""
        print("[CF Model] Training SVD (Custom Numpy SGD)...")
        
        # Hyperparameters
        n_factors = config.SVD_N_FACTORS
        n_epochs = config.SVD_N_EPOCHS
        lr = config.SVD_LR
        reg = config.SVD_REG
        
        # Build mappings
        unique_users = train_df['user_id'].unique()
        unique_items = train_df['anime_id'].unique()
        
        self.uid_map = {u: i for i, u in enumerate(unique_users)}
        self.iid_map = {item: j for j, item in enumerate(unique_items)}
        
        n_users = len(unique_users)
        n_items = len(unique_items)
        
        self.mu = train_df['rating'].mean()
        
        # Initialize parameters
        rng = np.random.RandomState(config.SEED)
        self.pu = rng.normal(0, 0.1, (n_users, n_factors)).astype(np.float32)
        self.qi = rng.normal(0, 0.1, (n_items, n_factors)).astype(np.float32)
        self.bu = np.zeros(n_users, dtype=np.float32)
        self.bi = np.zeros(n_items, dtype=np.float32)
        
        # Convert to numpy arrays for fast iteration
        users = np.array([self.uid_map[u] for u in train_df['user_id']], dtype=np.int32)
        items = np.array([self.iid_map[i] for i in train_df['anime_id']], dtype=np.int32)
        ratings = train_df['rating'].values.astype(np.float32)
        
        print(f"  Starting SGD for {n_epochs} epochs on {len(ratings):,} ratings...")
        
        # Optimization loop (SGD)
        for epoch in range(n_epochs):
            # We use a vectorized-like approach for python or just a loop. 
            # A direct python loop will be slow for 6M ratings, so we rely on numpy's fast operations where possible, 
            # but since SGD is sequential, we just do it via a simple loop.
            # To speed it up in pure Python without Cython, we'll process it in chunks or accept a small delay.
            err_sum = 0.0
            
            # Note: A pure python loop for 6M rows takes ~15-30s per epoch.
            for i in range(len(ratings)):
                u = users[i]
                item = items[i]
                r = ratings[i]
                
                # Predict
                dot = np.dot(self.pu[u], self.qi[item])
                pred = self.mu + self.bu[u] + self.bi[item] + dot
                
                # Error
                err = r - pred
                err_sum += err * err
                
                # Update biases
                self.bu[u] += lr * (err - reg * self.bu[u])
                self.bi[item] += lr * (err - reg * self.bi[item])
                
                # Update factors
                pu_u = self.pu[u].copy()
                self.pu[u] += lr * (err * self.qi[item] - reg * self.pu[u])
                self.qi[item] += lr * (err * pu_u - reg * self.qi[item])
                
            rmse = np.sqrt(err_sum / len(ratings))
            print(f"  Epoch {epoch + 1}/{n_epochs} | RMSE: {rmse:.4f}")
            
        print(f"  SVD trained: {n_factors} factors, {n_epochs} epochs")

    def predict_batch(self, user_ids, candidate_ids):
        """
        Predict CF scores for (user_ids, candidate_ids) pairs.

        Returns:
            cf_scores: shape (n_users, n_candidates) of float32
        """
        n_users = len(user_ids)
        n_cands = len(candidate_ids)

        Pu = np.zeros((n_users, self.pu.shape[1]), dtype=np.float32)
        Bu = np.zeros(n_users, dtype=np.float32)

        for i, uid in enumerate(user_ids):
            inner_u = self.uid_map.get(uid)
            if inner_u is not None:
                Pu[i] = self.pu[inner_u]
                Bu[i] = self.bu[inner_u]

        # Get item factors for candidates
        Qi_cand = np.zeros((n_cands, self.qi.shape[1]), dtype=np.float32)
        Bi_cand = np.zeros(n_cands, dtype=np.float32)

        for j, aid in enumerate(candidate_ids):
            inner_i = self.iid_map.get(aid, -1)
            if inner_i >= 0:
                Qi_cand[j] = self.qi[inner_i]
                Bi_cand[j] = self.bi[inner_i]

        # Compute scores: mu + bu + bi + pu @ qi.T
        cf_scores = (
            self.mu +
            Bu[:, None] +
            Bi_cand[None, :] +
            Pu @ Qi_cand.T
        ).astype(np.float32)

        return cf_scores

    def save_state(self, path):
        """Save model state to pickle file."""
        import pickle
        state = {
            'pu': self.pu,
            'qi': self.qi,
            'bu': self.bu,
            'bi': self.bi,
            'mu': self.mu,
            'uid_map': self.uid_map,
            'iid_map': self.iid_map,
        }
        with open(path, 'wb') as f:
            pickle.dump(state, f)
        print(f"  CF model state saved to {path}")

    def load_state(self, path):
        """Load model state from pickle file."""
        import pickle
        with open(path, 'rb') as f:
            state = pickle.load(f)
        self.pu = state['pu']
        self.qi = state['qi']
        self.bu = state['bu']
        self.bi = state['bi']
        self.mu = state['mu']
        self.uid_map = state['uid_map']
        self.iid_map = state['iid_map']
        print(f"  CF model state loaded from {path}")
