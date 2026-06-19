"""FastAPI server for anime recommendations — Giai đoạn 3 (with feedback loop)."""
import pickle
import re
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import numpy as np
import subprocess
import sys

from . import config
from .cf_model import CFModel
from .content_model import ContentModel
from .hybrid_recommender import HybridRecommender
from .database import init_database
from .analytics import FeedbackLogger, AnalyticsCalculator

# =============================================================================
# Request / Response Models
# =============================================================================

class RecommendationResponse(BaseModel):
    anime_id: int
    name: str
    genre: str
    score: float
    explanation: Optional[str] = None
    rating: Optional[float] = None
    members: Optional[int] = None
    type: Optional[str] = None
    episodes: Optional[int] = None


class RecommendationsRequest(BaseModel):
    user_id: int


class RecommendationsListResponse(BaseModel):
    user_id: int
    recommendations: List[RecommendationResponse]
    source: str = "hybrid"
    request_id: Optional[str] = None


class ColdStartRequest(BaseModel):
    """For new users who are not in the training dataset."""
    anime_ids: List[int]          # 5-10 anime they like
    ratings: Optional[List[float]] = None  # optional, defaults to 10.0


class ColdStartResponse(BaseModel):
    recommendations: List[RecommendationResponse]
    source: str = "content_based"
    request_id: Optional[str] = None


class AnimeInfoResponse(BaseModel):
    id: int
    name: str
    genre: str
    type: str
    episodes: int
    rating: float
    members: int
    synopsis: Optional[str] = None


class AnimeSearchResult(BaseModel):
    id: int
    name: str
    genre: str
    type: str
    rating: float
    members: int


class AnimeSearchResponse(BaseModel):
    results: List[AnimeSearchResult]
    total: int
    page: int
    page_size: int


class HealthResponse(BaseModel):
    status: str
    models_loaded: bool
    users_count: int
    anime_count: int


# New for Giai đoạn 3: Feedback endpoints
class FeedbackRequest(BaseModel):
    user_id: Optional[int] = None
    anime_id: int
    action: str  # 'click' or 'rate'
    rating: Optional[float] = None  # Required if action='rate'
    request_id: Optional[str] = None


class FeedbackResponse(BaseModel):
    status: str
    message: str


class AnalyticsResponse(BaseModel):
    period_days: int
    total_requests: int
    unique_users: int
    by_type: dict
    by_endpoint: dict
    interactions: dict
    ctr: float
    avg_clicks_per_request: float


class MetricsComparisonResponse(BaseModel):
    offline_metrics: dict
    online_metrics: dict
    correlation_note: str
    interpretation: dict


# =============================================================================
# Global State (singleton pattern)
# =============================================================================
_recommender: Optional[HybridRecommender] = None
_cf_model: Optional[CFModel] = None
_content_model: Optional[ContentModel] = None
_synopsis_map: dict = {}   # anime_id -> synopsis string


def load_models():
    """Load serialized models from disk (singleton — called once at startup)."""
    global _recommender, _cf_model, _content_model, _synopsis_map

    if _recommender is not None:
        return  # Already loaded

    print("[Server] Loading models...")

    # Validate files exist
    for path, label in [
        (config.SVD_MODEL_PATH, "SVD model"),
        (config.TEXT_EMBEDDINGS_PATH, "Content model"),
        (config.METADATA_PATH, "Metadata"),
    ]:
        if not path.exists():
            raise RuntimeError(
                f"{label} not found at {path}. Run 'python -m src.train_models' first."
            )

    # Load CF model
    _cf_model = CFModel()
    _cf_model.load_state(config.SVD_MODEL_PATH)

    # Load content model
    _content_model = ContentModel()
    _content_model.load_state(config.TEXT_EMBEDDINGS_PATH)

    # Load auxiliary data
    with open(config.METADATA_PATH, "rb") as f:
        aux_data = pickle.load(f)

    _content_model.tfidf = aux_data["tfidf_vectorizer"]
    _content_model.tsvd = aux_data["tsvd"]
    _content_model.candidate_aids = aux_data["candidate_aids"]

    # Build recommender
    _recommender = HybridRecommender(_cf_model, _content_model, {})
    _recommender.user_history = aux_data["user_history"]
    _recommender.anime_metadata = aux_data["anime_metadata"]

    # Build synopsis map from metadata
    for aid, meta in _recommender.anime_metadata.items():
        if "synopsis" in meta and meta["synopsis"]:
            _synopsis_map[aid] = meta["synopsis"]

    print(
        f"[Server] Models loaded — "
        f"{len(_recommender.user_history):,} users, "
        f"{len(_recommender.anime_metadata):,} anime"
    )


def _split_genres(genre_text: str) -> set:
    """Parse comma-separated genres into a normalized set."""
    if not genre_text:
        return set()
    return {
        item.strip().lower()
        for item in str(genre_text).split(",")
        if item.strip() and item.strip().lower() != "unknown"
    }


def _explain_for_known_user(user_id: int, anime_id: int) -> Optional[str]:
    """Explain a recommendation via genre overlap with the user's liked history."""
    if _recommender is None or user_id not in _recommender.user_history:
        return None

    target_meta = _recommender.get_anime_info(anime_id)
    if not target_meta:
        return None

    target_genres = _split_genres(target_meta.get("genre", ""))
    aids, ratings = _recommender.user_history[user_id]
    liked_pairs = sorted(
        [(int(aid), float(rating)) for aid, rating in zip(aids, ratings) if float(rating) >= 7],
        key=lambda item: item[1],
        reverse=True,
    )[:20]

    best_match = None
    best_overlap = set()
    for liked_aid, _ in liked_pairs:
        liked_meta = _recommender.get_anime_info(liked_aid)
        if not liked_meta:
            continue
        overlap = target_genres & _split_genres(liked_meta.get("genre", ""))
        if len(overlap) > len(best_overlap):
            best_overlap = overlap
            best_match = liked_meta.get("name")

    if best_overlap:
        genres = ", ".join(sorted(g.title() for g in best_overlap)[:3])
        if best_match:
            return f"Shares {genres} with anime you rated highly, e.g. {best_match}."
        return f"Shares {genres} with anime you rated highly."

    return "Recommended by the hybrid score from your rating history and content similarity."


def _explain_for_cold_start(selected_ids: List[int], anime_id: int) -> Optional[str]:
    """Explain a cold-start recommendation through genre overlap."""
    if _recommender is None:
        return None

    target_meta = _recommender.get_anime_info(anime_id)
    if not target_meta:
        return None

    target_genres = _split_genres(target_meta.get("genre", ""))
    for selected_id in selected_ids:
        meta = _recommender.get_anime_info(selected_id)
        if not meta:
            continue
        overlap = target_genres & _split_genres(meta.get("genre", ""))
        if overlap:
            genres = ", ".join(sorted(g.title() for g in overlap)[:3])
            return f"Matches your selected taste: {genres}, similar to {meta.get('name')}."

    return "Recommended from text and genre similarity to your selected anime."


# =============================================================================
# FastAPI App
# =============================================================================
app = FastAPI(
    title="Anime Recommendation System",
    description="Hybrid recommendation system (CF + content-based) — КНИР 2",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    """Load models and initialize database when server starts."""
    load_models()
    init_database()  # Initialize feedback database


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check():
    """Health check — confirms models are loaded and ready."""
    return {
        "status": "ok",
        "models_loaded": _recommender is not None,
        "users_count": len(_recommender.user_history) if _recommender else 0,
        "anime_count": len(_recommender.anime_metadata) if _recommender else 0,
    }


# ---------------------------------------------------------------------------
# Recommendations — existing users (hybrid CF + content)
# ---------------------------------------------------------------------------

@app.post("/recommend", response_model=RecommendationsListResponse, tags=["recommendations"])
async def get_recommendations(request: RecommendationsRequest, k: int = 10):
    """
    Get top-K hybrid recommendations for a known user.

    - Uses SVD collaborative filtering (35%) + content similarity (65%)
    - User must exist in the training dataset
    - Logs request for online metrics calculation
    """
    if _recommender is None:
        raise HTTPException(status_code=500, detail="Models not loaded")

    user_id = request.user_id

    if user_id not in _recommender.user_history:
        raise HTTPException(
            status_code=404,
            detail=f"User {user_id} not found in training data. Use /recommend/cold-start for new users.",
        )

    recommendations = _recommender.recommend(user_id, k=k)

    rec_list = []
    for anime_id, score in recommendations:
        meta = _recommender.get_anime_info(anime_id)
        if meta:
            rec_list.append(
                RecommendationResponse(
                    anime_id=anime_id,
                    name=meta["name"],
                    genre=meta.get("genre", ""),
                    score=round(float(score), 4),
                    explanation=_explain_for_known_user(user_id, anime_id),
                    rating=meta.get("rating"),
                    members=meta.get("members"),
                    type=meta.get("type"),
                    episodes=meta.get("episodes"),
                )
            )

    # Log request for analytics
    request_id = FeedbackLogger.log_request(
        user_id=user_id,
        endpoint="/recommend",
        user_type="known",
        parameters={"k": k},
        recommendations=rec_list,
    )

    return RecommendationsListResponse(
        user_id=user_id,
        recommendations=rec_list,
        source="hybrid",
        request_id=request_id,
    )


# ---------------------------------------------------------------------------
# Recommendations — cold-start (new users, content-based only)
# ---------------------------------------------------------------------------

@app.post("/recommend/cold-start", response_model=ColdStartResponse, tags=["recommendations"])
async def cold_start_recommend(request: ColdStartRequest, k: int = 10):
    """
    Content-based recommendations for new users not in the training dataset.

    - Accepts 5-10 anime_ids the user says they like
    - Uses TF-IDF + LSA text similarity + genre Jaccard to compute scores
    - No collaborative filtering (no user history needed)
    """
    if _recommender is None:
        raise HTTPException(status_code=500, detail="Models not loaded")

    anime_ids = request.anime_ids
    if not anime_ids:
        raise HTTPException(status_code=400, detail="Provide at least 1 anime_id")

    # Default ratings: treat all liked anime as rating 10
    ratings = request.ratings
    if ratings is None or len(ratings) != len(anime_ids):
        ratings = [10.0] * len(anime_ids)

    # Filter to anime that are in our content model
    valid_pairs = [
        (aid, r)
        for aid, r in zip(anime_ids, ratings)
        if aid in _content_model.full_idx
    ]

    if not valid_pairs:
        raise HTTPException(
            status_code=422,
            detail="None of the provided anime_ids are in our content model. Try different IDs.",
        )

    aids_arr = np.array([p[0] for p in valid_pairs], dtype=int)
    ratings_arr = np.array([p[1] for p in valid_pairs], dtype=float)

    # Content-based scores (same as in hybrid, but no CF component)
    content_score = _content_model.get_content_scores(aids_arr, ratings_arr)

    # Normalize
    mn, mx = content_score.min(), content_score.max()
    if mx > mn:
        norm_score = (content_score - mn) / (mx - mn)
    else:
        norm_score = np.zeros_like(content_score, dtype=np.float32)

    # Mask input items
    seen_set = set(aids_arr.tolist())
    candidate_ids = _content_model.candidate_aids
    for i, aid in enumerate(candidate_ids):
        if aid in seen_set:
            norm_score[i] = -1e9

    top_indices = np.argsort(-norm_score)[:k]

    rec_list = []
    for i in top_indices:
        if norm_score[i] < -1e8:
            continue
        anime_id = int(candidate_ids[i])
        meta = _recommender.get_anime_info(anime_id)
        if meta:
            rec_list.append(
                RecommendationResponse(
                    anime_id=anime_id,
                    name=meta["name"],
                    genre=meta.get("genre", ""),
                    score=round(float(norm_score[i]), 4),
                    explanation=_explain_for_cold_start(anime_ids, anime_id),
                    rating=meta.get("rating"),
                    members=meta.get("members"),
                    type=meta.get("type"),
                    episodes=meta.get("episodes"),
                )
            )

    # Log request for analytics (no user_id for cold-start)
    request_id = FeedbackLogger.log_request(
        user_id=None,
        endpoint="/recommend/cold-start",
        user_type="new",
        parameters={"k": k, "num_selected": len(anime_ids)},
        recommendations=rec_list,
    )

    return ColdStartResponse(
        recommendations=rec_list,
        source="content_based",
        request_id=request_id,
    )


# ---------------------------------------------------------------------------
# Anime detail
# ---------------------------------------------------------------------------

@app.get("/anime/{anime_id}", response_model=AnimeInfoResponse, tags=["anime"])
async def get_anime_info(anime_id: int):
    """Get full metadata for a single anime by ID."""
    if _recommender is None:
        raise HTTPException(status_code=500, detail="Models not loaded")

    meta = _recommender.get_anime_info(anime_id)
    if not meta:
        raise HTTPException(status_code=404, detail=f"Anime {anime_id} not found")

    return AnimeInfoResponse(
        id=meta["id"],
        name=meta["name"],
        genre=meta.get("genre", ""),
        type=meta.get("type", "Unknown"),
        episodes=meta.get("episodes", 0),
        rating=meta.get("rating", 0.0),
        members=meta.get("members", 0),
        synopsis=_synopsis_map.get(anime_id),
    )


# ---------------------------------------------------------------------------
# Anime search / browse
# ---------------------------------------------------------------------------

@app.get("/anime", response_model=AnimeSearchResponse, tags=["anime"])
async def search_anime(
    q: Optional[str] = Query(None, description="Search by name (case-insensitive)"),
    genre: Optional[str] = Query(None, description="Filter by genre (partial match)"),
    type: Optional[str] = Query(None, description="Filter by type: TV, Movie, OVA, etc."),
    page: int = Query(1, ge=1, le=10000, description="Page number (max 10000)"),
    page_size: int = Query(20, ge=1, le=100, description="Results per page (max 100)"),
):
    """
    Search and browse anime.

    - `q`: name search (case-insensitive substring match)
    - `genre`: genre filter (e.g. 'Action', 'Romance')
    - `type`: type filter (e.g. 'TV', 'Movie')
    - Sorted by members (popularity) descending
    """
    if _recommender is None:
        raise HTTPException(status_code=500, detail="Models not loaded")

    all_anime = list(_recommender.anime_metadata.values())

    # Filter
    if q:
        q_lower = q.lower()
        all_anime = [a for a in all_anime if q_lower in a.get("name", "").lower()]

    if genre:
        genre_lower = genre.lower()
        all_anime = [
            a for a in all_anime
            if genre_lower in a.get("genre", "").lower()
        ]

    if type:
        type_lower = type.lower()
        all_anime = [
            a for a in all_anime
            if a.get("type", "").lower() == type_lower
        ]

    # Sort by popularity
    all_anime.sort(key=lambda a: a.get("members", 0), reverse=True)

    total = len(all_anime)
    start = (page - 1) * page_size
    end = start + page_size
    page_items = all_anime[start:end]

    results = [
        AnimeSearchResult(
            id=a["id"],
            name=a["name"],
            genre=a.get("genre", ""),
            type=a.get("type", "Unknown"),
            rating=a.get("rating", 0.0),
            members=a.get("members", 0),
        )
        for a in page_items
    ]

    return AnimeSearchResponse(
        results=results,
        total=total,
        page=page,
        page_size=page_size,
    )


# ---------------------------------------------------------------------------
# Feedback and Analytics (Giai đoạn 3)
# ---------------------------------------------------------------------------

@app.post("/feedback", response_model=FeedbackResponse, tags=["feedback"])
async def submit_feedback(request: FeedbackRequest):
    """
    Log user feedback (clicks, ratings) for online learning.

    - action: 'click' (user clicked on recommendation) or 'rate' (user rated anime)
    - rating: Required if action='rate' (1-10)
    """
    if request.action not in ['click', 'rate']:
        raise HTTPException(status_code=400, detail="Action must be 'click' or 'rate'")

    user_id = request.user_id if request.user_id is not None else 0

    if request.action == 'rate' and (request.rating is None or not (1 <= request.rating <= 10)):
        raise HTTPException(status_code=400, detail="Rating must be 1-10")

    try:
        FeedbackLogger.log_interaction(
            user_id=user_id,
            anime_id=request.anime_id,
            action=request.action,
            rating=request.rating,
        )

        if request.action == "click":
            if request.request_id:
                FeedbackLogger.log_click(request.request_id, request.anime_id)
            else:
                FeedbackLogger.log_click_for_latest_request(request.user_id, request.anime_id)

        if request.action == "rate" and request.rating is not None:
            FeedbackLogger.log_rating(user_id, request.anime_id, request.rating)

        return FeedbackResponse(
            status="success",
            message=f"Feedback logged: {request.action} on anime {request.anime_id}",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to log feedback: {str(e)}")


@app.get("/analytics/stats", response_model=AnalyticsResponse, tags=["analytics"])
async def get_analytics(days: int = 7):
    """Get online analytics stats for the last N days."""
    try:
        stats = AnalyticsCalculator.get_stats(days)
        return AnalyticsResponse(**stats)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to calculate stats: {str(e)}")


@app.get("/analytics/metrics-comparison", response_model=MetricsComparisonResponse, tags=["analytics"])
async def compare_metrics(
    offline_f1: float = 0.1044,
    offline_recall: float = 0.0676,
    offline_ndcg: float = 0.1587,
):
    """
    Compare online metrics (CTR) with offline metrics (F1, Recall, NDCG) from КНИР 1.

    This analysis answers: "Do offline metrics predict online performance?"

    Default values are from КНИР 1 final results.
    """
    try:
        comparison = AnalyticsCalculator.compare_with_offline_metrics(
            offline_f1=offline_f1,
            offline_recall=offline_recall,
            offline_ndcg=offline_ndcg,
        )
        return MetricsComparisonResponse(**comparison)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compare metrics: {str(e)}")


# ---------------------------------------------------------------------------
# Admin Tasks
# ---------------------------------------------------------------------------

@app.post("/admin/retrain", tags=["admin"])
async def trigger_retraining(background_tasks: BackgroundTasks):
    """
    Trigger the model retraining script in the background.
    """
    def run_script():
        try:
            print("[Admin] Starting retraining script...")
            subprocess.run([sys.executable, "retrain_models.py"], check=True)
            print("[Admin] Retraining completed successfully.")
            # Note: We don't automatically reload models here to avoid thread locking issues.
            # In a production app, we would use a proper worker queue (Celery) or reload the server.
        except subprocess.CalledProcessError as e:
            print(f"[Admin] Retraining failed: {e}")

    background_tasks.add_task(run_script)
    return {
        "status": "success",
        "message": "Retraining task started in the background. Check server console for logs."
    }
