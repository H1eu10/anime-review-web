"""Demo script showing API usage."""
import requests
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def demo():
    print("="*70)
    print("  ANIME RECOMMENDATION SYSTEM - API DEMO")
    print("="*70)

    # 1. Health check
    print("\n[1] Health Check")
    print("-" * 70)
    resp = requests.get(f"{BASE_URL}/health")
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")

    # 2. Get recommendations for user 3
    print("\n[2] Get Recommendations for User 3")
    print("-" * 70)
    resp = requests.post(
        f"{BASE_URL}/recommend",
        json={"user_id": 3},
        params={"k": 5}
    )
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        data = resp.json()
        print(f"User ID: {data['user_id']}")
        print(f"Number of recommendations: {len(data['recommendations'])}\n")
        for i, rec in enumerate(data['recommendations'], 1):
            print(f"  {i}. {rec['name']}")
            print(f"     ID: {rec['anime_id']}")
            print(f"     Genre: {rec['genre']}")
            print(f"     Score: {rec['score']:.4f}\n")

    # 3. Get anime info
    print("[3] Get Anime Info")
    print("-" * 70)
    if resp.status_code == 200 and data['recommendations']:
        anime_id = data['recommendations'][0]['anime_id']
        resp = requests.get(f"{BASE_URL}/anime/{anime_id}")
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            anime = resp.json()
            print(f"Name: {anime['name']}")
            print(f"Genre: {anime['genre']}")
            print(f"Type: {anime['type']}")
            print(f"Episodes: {anime['episodes']}")
            print(f"Rating: {anime['rating']}")
            print(f"Members: {anime['members']:,}")

    # 4. Test different K values
    print("\n[4] Test Different K Values")
    print("-" * 70)
    for k in [3, 5, 10]:
        resp = requests.post(
            f"{BASE_URL}/recommend",
            json={"user_id": 5},
            params={"k": k}
        )
        if resp.status_code == 200:
            recs = resp.json()['recommendations']
            print(f"  K={k:2d} → {len(recs)} recommendations returned")

    # 5. Error handling
    print("\n[5] Error Handling")
    print("-" * 70)
    resp = requests.post(
        f"{BASE_URL}/recommend",
        json={"user_id": 999999}
    )
    print(f"Non-existent user (999999): Status {resp.status_code}")
    if resp.status_code != 200:
        print(f"Error: {resp.json()['detail']}")

    print("\n" + "="*70)
    print("  DEMO COMPLETE")
    print("="*70)


if __name__ == "__main__":
    try:
        demo()
    except requests.exceptions.ConnectionError:
        print("ERROR: Could not connect to API server")
        print("Make sure to run: python run_server.py")
        print("And wait for the server to fully start")
