"""
Start the FastAPI backend server for AniRec.
Run this from the project root: python run_server.py
"""
import uvicorn
from src import config

if __name__ == "__main__":
    print("=" * 55)
    print("  AniRec — Anime Recommendation API")
    print(f"  http://{config.HOST}:{config.PORT}")
    print(f"  Docs: http://{config.HOST}:{config.PORT}/docs")
    print("=" * 55)
    uvicorn.run(
        "src.main:app",
        host=config.HOST,
        port=config.PORT,
        reload=False,   # Set True for development
        log_level="info",
    )
