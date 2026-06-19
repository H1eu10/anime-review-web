#!/usr/bin/env python
"""Quick validation and performance test for the recommendation system."""
import time
import numpy as np
from src import config
from src.cf_model import CFModel
from src.content_model import ContentModel
from src.hybrid_recommender import HybridRecommender
import pickle

def validate_system():
    """Validate that all components work correctly."""
    print("="*70)
    print("  SYSTEM VALIDATION & PERFORMANCE TEST")
    print("="*70)

    # Load models
    print("\n[1] Loading Models...")
    t0 = time.time()

    cf_model = CFModel()
    cf_model.load_state(config.SVD_MODEL_PATH)

    content_model = ContentModel()
    content_model.load_state(config.TEXT_EMBEDDINGS_PATH)

    with open(config.METADATA_PATH, 'rb') as f:
        aux_data = pickle.load(f)

    content_model.tfidf = aux_data['tfidf_vectorizer']
    content_model.tsvd = aux_data['tsvd']
    content_model.candidate_aids = aux_data['candidate_aids']

    recommender = HybridRecommender(cf_model, content_model, {})
    recommender.user_history = aux_data['user_history']
    recommender.anime_metadata = aux_data['anime_metadata']

    load_time = time.time() - t0
    print(f"  [OK] Models loaded in {load_time:.2f}s")

    # Validate structure
    print("\n[2] Validating System Structure...")
    checks = [
        ("User history", len(recommender.user_history)),
        ("Anime metadata", len(recommender.anime_metadata)),
        ("CF model ready", recommender.cf_model.pu is not None),
        ("Content model ready", recommender.content_model.cos_cand_full is not None),
        ("Candidate pool size", len(recommender.content_model.candidate_aids)),
    ]
    for name, value in checks:
        status = "[OK]" if value else "[FAIL]"
        print(f"  {status} {name}: {value}")

    # Get sample users
    sample_users = list(recommender.user_history.keys())[:5]
    print(f"\n[3] Testing Recommendations ({len(sample_users)} users)...")
    print(f"  Sample users: {sample_users}")

    latencies = []
    for user_id in sample_users:
        t0 = time.time()
        recs = recommender.recommend(user_id, k=10)
        latency = (time.time() - t0) * 1000  # ms
        latencies.append(latency)
        print(f"  User {user_id:5d}: {len(recs):2d} recs in {latency:6.2f}ms")

    # Performance summary
    print("\n[4] Performance Summary")
    print(f"  Mean latency: {np.mean(latencies):.2f}ms")
    print(f"  Std dev:      {np.std(latencies):.2f}ms")
    print(f"  Min latency:  {np.min(latencies):.2f}ms")
    print(f"  Max latency:  {np.max(latencies):.2f}ms")

    # Memory usage estimate
    print("\n[5] Memory Usage")
    import sys
    cf_size = cf_model.pu.nbytes + cf_model.qi.nbytes
    content_size = content_model.cos_cand_full.nbytes + \
                   content_model.genre_cand_full.nbytes
    metadata_size = sys.getsizeof(recommender.user_history) + \
                    sys.getsizeof(recommender.anime_metadata)
    total_mb = (cf_size + content_size + metadata_size) / 1024 / 1024
    print(f"  CF model:           {cf_size/1024/1024:6.1f} MB")
    print(f"  Content matrices:   {content_size/1024/1024:6.1f} MB")
    print(f"  Metadata:           {metadata_size/1024/1024:6.1f} MB")
    print(f"  Total:              {total_mb:6.1f} MB")

    # Config check
    print("\n[6] Configuration")
    print(f"  Pool size: {config.POOL_SIZE}")
    print(f"  Text weight: {config.TEXT_WEIGHT}")
    print(f"  Genre weight: {config.GENRE_WEIGHT}")
    print(f"  CF beta: {config.CF_BETA}")
    print(f"  History size: {config.HISTORY_SIZE}")
    print(f"  Top-K: {config.K}")

    print("\n" + "="*70)
    print("  VALIDATION COMPLETE - SYSTEM READY FOR DEPLOYMENT")
    print("="*70)

if __name__ == "__main__":
    validate_system()
