"""Train and serialize models."""
import time
import pickle
from . import config
from .data_loader import prepare_data
from .cf_model import CFModel
from .content_model import ContentModel
from .hybrid_recommender import HybridRecommender

def train_and_save_all_models():
    """Train all models and save to disk."""
    print("="*70)
    print("  TRAINING AND SERIALIZING MODELS")
    print("="*70)

    # Prepare data
    (train_df, test_df, anime_genres, user_relevant, users_with_rel,
     train_users, train_anime, synopsis_df) = prepare_data()

    # Train CF model
    print("\n[CF Model] Training collaborative filtering...")
    cf_model = CFModel()
    cf_model.train(train_df)

    # Build content model
    print("\n[Content Model] Building content-based model...")
    content_model = ContentModel()
    anime_id_list, cos_mat = content_model.build_text_embeddings(synopsis_df, train_anime)
    genre_sim = content_model.build_genre_similarity(anime_genres, anime_id_list)

    # Load data for candidate pool building
    import pandas as pd
    anime_df = pd.read_csv(config.ANIME_CSV)
    content_model.build_candidate_pool(cos_mat, genre_sim, train_df, anime_id_list, train_anime)

    # Build hybrid recommender
    print("\n[Hybrid] Building hybrid recommender...")
    recommender = HybridRecommender(cf_model, content_model, anime_genres)
    recommender.build_user_history(train_df)
    recommender.build_anime_metadata(anime_df)

    # Save models
    print("\n[Serialization] Saving models...")
    cf_model.save_state(config.SVD_MODEL_PATH)

    # Save content model
    content_model.save_state(config.TEXT_EMBEDDINGS_PATH)

    # Save vectorizers and auxiliary data
    auxiliary_data = {
        'tfidf_vectorizer': content_model.tfidf,
        'tsvd': content_model.tsvd,
        'candidate_aids': content_model.candidate_aids,
        'user_history': recommender.user_history,
        'anime_metadata': recommender.anime_metadata,
    }
    with open(config.METADATA_PATH, 'wb') as f:
        pickle.dump(auxiliary_data, f)
    print(f"  Auxiliary data saved to {config.METADATA_PATH}")

    print("\n" + "="*70)
    print(f"  Models saved successfully!")
    print(f"  - SVD model: {config.SVD_MODEL_PATH}")
    print(f"  - Content matrices: {config.TEXT_EMBEDDINGS_PATH}")
    print(f"  - Metadata: {config.METADATA_PATH}")
    print("="*70)

if __name__ == '__main__':
    train_and_save_all_models()
