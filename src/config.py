"""Configuration for the anime recommendation system."""
import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "Anime Recommendations Database"
SYNOPSIS_DIR = BASE_DIR / "Anime Synopsis Dataset"
MODELS_DIR = BASE_DIR / "models"

# Ensure models directory exists
MODELS_DIR.mkdir(exist_ok=True)

# Data files
ANIME_CSV = DATA_DIR / "anime.csv"
RATING_CSV = DATA_DIR / "rating.csv"
SYNOPSIS_CSV = SYNOPSIS_DIR / "anime_with_synopsis.csv"

# Serialized models paths
SVD_MODEL_PATH = MODELS_DIR / "svd_model.pkl"
TEXT_EMBEDDINGS_PATH = MODELS_DIR / "text_embeddings.npz"
GENRE_SIMILARITY_PATH = MODELS_DIR / "genre_similarity.npz"
TFIDF_VECTORIZER_PATH = MODELS_DIR / "tfidf_vectorizer.pkl"
TSVD_PATH = MODELS_DIR / "tsvd.pkl"
METADATA_PATH = MODELS_DIR / "metadata.pkl"

# Model parameters (optimized from КНИР 1)
HISTORY_SIZE = 20
TEXT_WEIGHT = 0.70
GENRE_WEIGHT = 0.30
POOL_SIZE = 1000
CF_BETA = 0.35
K = 10  # Top-K recommendations
THRESH = 6  # Rating threshold for relevance
POS_THRESH = 7

SVD_N_FACTORS = 150
SVD_N_EPOCHS = 40
SVD_LR = 0.01
SVD_REG = 0.01

# Data filtering
MIN_USER_RATINGS = 30
MIN_ANIME_RATINGS = 50

# Text processing
TFIDF_MAX_FEATURES = 10000
TFIDF_NGRAM_RANGE = (1, 2)
SVD_N_COMPONENTS = 384

# Server
HOST = "127.0.0.1"
PORT = 8000
RELOAD = True

# Random seed
SEED = 42
