"""Logging and analytics utilities for feedback tracking."""
import sqlite3
import json
import uuid
from typing import List, Dict, Optional

from pydantic import BaseModel

from . import config
from .database import init_database

DB_PATH = config.BASE_DIR / "data" / "recommendations.db"


def _json_default(value):
    """Convert numpy/pydantic values into JSON-safe primitives."""
    if hasattr(value, "item"):
        return value.item()
    if isinstance(value, BaseModel):
        return value.model_dump()
    return str(value)


def _recommendation_to_dict(recommendation):
    if isinstance(recommendation, BaseModel):
        recommendation = recommendation.model_dump()
    return {
        "id": recommendation.get("anime_id") or recommendation.get("id"),
        "name": recommendation.get("name"),
        "score": recommendation.get("score"),
    }

class FeedbackLogger:
    """Log user interactions and recommendations for analytics."""

    @staticmethod
    def log_request(
        user_id: Optional[int],
        endpoint: str,
        user_type: str,  # 'known' or 'new'
        parameters: Dict,
        recommendations: List[Dict],
    ) -> str:
        """
        Log a recommendation request.
        Returns: request_id
        """
        init_database(verbose=False)
        request_id = str(uuid.uuid4())
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute('''
        INSERT INTO request_logs
        (request_id, user_id, endpoint, user_type, parameters, recommendations)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            request_id,
            user_id,
            endpoint,
            user_type,
            json.dumps(parameters, default=_json_default),
            json.dumps([_recommendation_to_dict(r) for r in recommendations], default=_json_default),
        ))
        conn.commit()
        conn.close()

        return request_id

    @staticmethod
    def log_interaction(
        user_id: int,
        anime_id: int,
        action: str,  # 'click', 'rate'
        rating: Optional[float] = None,
    ):
        """Log a user interaction (click or rating)."""
        init_database(verbose=False)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute('''
        INSERT INTO user_interactions (user_id, anime_id, action, rating)
        VALUES (?, ?, ?, ?)
        ''', (user_id, anime_id, action, rating))

        conn.commit()
        conn.close()

    @staticmethod
    def log_rating(user_id: int, anime_id: int, rating: float):
        """Persist a rating as training feedback for the retraining pipeline."""
        init_database(verbose=False)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute('''
        INSERT INTO user_ratings (user_id, anime_id, rating, source)
        VALUES (?, ?, ?, 'feedback')
        ON CONFLICT(user_id, anime_id, source)
        DO UPDATE SET rating = excluded.rating, timestamp = CURRENT_TIMESTAMP
        ''', (user_id, anime_id, rating))

        conn.commit()
        conn.close()

    @staticmethod
    def log_click(request_id: str, anime_id: int):
        """Record that user clicked on a recommendation."""
        init_database(verbose=False)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Get existing clicked_ids
        cursor.execute('''
        SELECT clicked_ids FROM request_logs WHERE request_id = ?
        ''', (request_id,))
        row = cursor.fetchone()

        if row:
            try:
                clicked_ids = json.loads(row[0]) if row[0] else []
            except:
                clicked_ids = []

            if anime_id not in clicked_ids:
                clicked_ids.append(anime_id)

            cursor.execute('''
            UPDATE request_logs SET clicked_ids = ? WHERE request_id = ?
            ''', (json.dumps(clicked_ids), request_id))

        conn.commit()
        conn.close()

    @staticmethod
    def log_click_for_latest_request(user_id: Optional[int], anime_id: int):
        """Attach a click to the latest matching recommendation request."""
        init_database(verbose=False)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        if user_id is None:
            cursor.execute('''
            SELECT request_id, recommendations, clicked_ids
            FROM request_logs
            ORDER BY datetime(timestamp) DESC, id DESC
            LIMIT 20
            ''')
        else:
            cursor.execute('''
            SELECT request_id, recommendations, clicked_ids
            FROM request_logs
            WHERE user_id = ?
            ORDER BY datetime(timestamp) DESC, id DESC
            LIMIT 20
            ''', (user_id,))

        for request_id, recommendations_raw, clicked_raw in cursor.fetchall():
            try:
                recommendations = json.loads(recommendations_raw or "[]")
            except json.JSONDecodeError:
                recommendations = []

            if not any(int(item.get("id", -1)) == anime_id for item in recommendations):
                continue

            try:
                clicked_ids = json.loads(clicked_raw) if clicked_raw else []
            except json.JSONDecodeError:
                clicked_ids = []

            if anime_id not in clicked_ids:
                clicked_ids.append(anime_id)

            cursor.execute('''
            UPDATE request_logs SET clicked_ids = ? WHERE request_id = ?
            ''', (json.dumps(clicked_ids), request_id))
            break

        conn.commit()
        conn.close()


class AnalyticsCalculator:
    """Calculate online metrics (CTR, etc)."""

    @staticmethod
    def calculate_ctr(days: int = 7) -> float:
        """
        Calculate Click-Through Rate from request logs.
        CTR = (requests with clicks) / (total requests) in last N days
        """
        init_database(verbose=False)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(f'''
        SELECT
            COUNT(DISTINCT CASE WHEN clicked_ids IS NOT NULL AND clicked_ids != '[]' THEN id END) as clicked_requests,
            COUNT(DISTINCT id) as total_requests
        FROM request_logs
        WHERE datetime(timestamp) >= datetime('now', '-{days} days')
        ''')

        row = cursor.fetchone()
        conn.close()

        if row and row[1] > 0:
            return row[0] / row[1]
        return 0.0

    @staticmethod
    def calculate_avg_clicks_per_request(days: int = 7) -> float:
        """Average number of clicks per recommendation request."""
        init_database(verbose=False)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(f'''
        SELECT clicked_ids
        FROM request_logs
        WHERE datetime(timestamp) >= datetime('now', '-{days} days')
            AND clicked_ids IS NOT NULL AND clicked_ids != '[]'
        ''')

        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return 0.0

        click_counts = []
        for (clicked_raw,) in rows:
            try:
                click_counts.append(len(json.loads(clicked_raw or "[]")))
            except json.JSONDecodeError:
                continue

        return float(sum(click_counts) / len(click_counts)) if click_counts else 0.0

    @staticmethod
    def get_stats(days: int = 7) -> Dict:
        """Get comprehensive analytics stats."""
        init_database(verbose=False)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Total requests
        cursor.execute(f'''
        SELECT COUNT(*) FROM request_logs
        WHERE datetime(timestamp) >= datetime('now', '-{days} days')
        ''')
        total_requests = cursor.fetchone()[0]

        # Unique users
        cursor.execute(f'''
        SELECT COUNT(DISTINCT user_id) FROM request_logs
        WHERE datetime(timestamp) >= datetime('now', '-{days} days')
        ''')
        unique_users = cursor.fetchone()[0]

        # Requests by type
        cursor.execute(f'''
        SELECT user_type, COUNT(*) FROM request_logs
        WHERE datetime(timestamp) >= datetime('now', '-{days} days')
        GROUP BY user_type
        ''')
        by_type = {row[0]: row[1] for row in cursor.fetchall()}

        # Requests by endpoint
        cursor.execute(f'''
        SELECT endpoint, COUNT(*) FROM request_logs
        WHERE datetime(timestamp) >= datetime('now', '-{days} days')
        GROUP BY endpoint
        ''')
        by_endpoint = {row[0]: row[1] for row in cursor.fetchall()}

        # User interactions
        cursor.execute(f'''
        SELECT action, COUNT(*) FROM user_interactions
        WHERE datetime(timestamp) >= datetime('now', '-{days} days')
        GROUP BY action
        ''')
        interactions = {row[0]: row[1] for row in cursor.fetchall()}

        conn.close()

        return {
            'period_days': days,
            'total_requests': total_requests,
            'unique_users': unique_users,
            'by_type': by_type,
            'by_endpoint': by_endpoint,
            'interactions': interactions,
            'ctr': AnalyticsCalculator.calculate_ctr(days),
            'avg_clicks_per_request': AnalyticsCalculator.calculate_avg_clicks_per_request(days),
        }

    @staticmethod
    def compare_with_offline_metrics(offline_f1: float, offline_recall: float, offline_ndcg: float) -> Dict:
        """
        Compare online metrics with offline metrics from КНИР 1.

        This is the key analysis: do offline metrics correlate with online performance?
        """
        online_ctr = AnalyticsCalculator.calculate_ctr(days=30)

        return {
            'offline_metrics': {
                'f1': offline_f1,
                'recall@10': offline_recall,
                'ndcg@10': offline_ndcg,
            },
            'online_metrics': {
                'ctr_30d': online_ctr,
            },
            'correlation_note': 'Higher offline F1 should correlate with higher online CTR if model is good',
            'interpretation': {
                'offline_f1': f'{offline_f1:.4f} - Offline precision/recall balance',
                'online_ctr': f'{online_ctr:.2%} - Real users clicking recommendations',
            }
        }
