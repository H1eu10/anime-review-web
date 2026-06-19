"""
Гибридная система рекомендации аниме — ФИНАЛЬНАЯ ОЦЕНКА (ПОЛНЫЕ ДАННЫЕ)
Автор: Фам Минь Хиеу, МПИ-25-1
================================================================================
Конфигурация (лучшая по результатам тюнинга):
  - history_size = 20
  - text_weight = 0.70, genre_weight = 0.30
  - negative_signal = выключен (neg_weight = 0.0)
  - hybrid_cf = выключен (cf_beta = 0.0)
  - candidate pool = top-1000 по популярности
  - Используются ВСЕ пользователи (41k)
Вычисляет: Precision@10, Recall@10, F1, NDCG@10
Результат сохраняется в final_results.csv и выводится на экран.
"""

import numpy as np
import pandas as pd
import warnings
import time
from collections import defaultdict
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from sklearn.metrics.pairwise import cosine_similarity
from scipy.sparse import lil_matrix

warnings.filterwarnings("ignore")
SEED = 42
np.random.seed(SEED)

# -------------------------------------------------------------------
# ПАРАМЕТРЫ (лучшая конфигурация)
# -------------------------------------------------------------------
HISTORY_SIZE = 20
TEXT_WEIGHT = 0.70
GENRE_WEIGHT = 0.30   # = 1 - TEXT_WEIGHT
POOL_SIZE = 1000
K = 10
THRESH = 6

# -------------------------------------------------------------------
# ПУТИ К ФАЙЛАМ (измените при необходимости)
# -------------------------------------------------------------------
ANIME_CSV    = "Anime Recommendations Database/anime.csv"
RATING_CSV   = "Anime Recommendations Database/rating.csv"
SYNOPSIS_CSV = "Anime Synopsis Dataset/anime_with_synopsis.csv"

print("="*70)
print("  ФИНАЛЬНАЯ ОЦЕНКА РЕКОМЕНДАТЕЛЬНОЙ СИСТЕМЫ (ВСЕ ПОЛЬЗОВАТЕЛИ)")
print("="*70)
print(f"Конфигурация: history_size={HISTORY_SIZE}, text_weight={TEXT_WEIGHT}, "
      f"genre_weight={GENRE_WEIGHT}, pool_size={POOL_SIZE}\n")

# -------------------------------------------------------------------
# 1. ЗАГРУЗКА И ПРЕДОБРАБОТКА
# -------------------------------------------------------------------
print("[1/5] Загрузка и предобработка...")
anime_df    = pd.read_csv(ANIME_CSV)
rating_df   = pd.read_csv(RATING_CSV)
synopsis_df = pd.read_csv(SYNOPSIS_CSV)
print(f"   anime.csv: {len(anime_df):,} | rating.csv: {len(rating_df):,} | synopsis: {len(synopsis_df):,}")

# Жанры
anime_genres = {}
for _, row in anime_df.iterrows():
    g = row['genre']
    if isinstance(g, str):
        genres = [x.strip() for x in g.split(',')]
    else:
        genres = []
    anime_genres[row['anime_id']] = set(genres)

# Фильтрация (как в предыдущих экспериментах)
df = rating_df[rating_df['rating'] != -1].copy()
user_counts = df['user_id'].value_counts()
active_users = user_counts[user_counts >= 30].index
df = df[df['user_id'].isin(active_users)]
anime_counts = df['anime_id'].value_counts()
popular_anime = anime_counts[anime_counts >= 50].index
df = df[df['anime_id'].isin(popular_anime)]

print(f"   После фильтрации: {len(df):,} записей | {df['user_id'].nunique():,} users | {df['anime_id'].nunique():,} anime")

# Разбивка train/test
train_df, test_df = train_test_split(df, test_size=0.20, random_state=SEED)
train_users = set(train_df['user_id'])
train_anime = set(train_df['anime_id'])
test_df = test_df[test_df['user_id'].isin(train_users) & test_df['anime_id'].isin(train_anime)]
print(f"   Train: {len(train_df):,} | Test: {len(test_df):,}")

# Релевантные аниме для каждого пользователя (из тестовой выборки)
user_relevant = defaultdict(set)
for _, row in test_df.iterrows():
    if row['rating'] >= THRESH:
        user_relevant[row['user_id']].add(row['anime_id'])

# Оставляем только пользователей, у которых есть >=2 релевантных (для корректной оценки)
users_with_rel = [u for u in user_relevant if len(user_relevant[u]) >= 2]
print(f"   Пользователей для оценки (≥2 relevant): {len(users_with_rel):,}")

# -------------------------------------------------------------------
# 2. ТЕКСТОВЫЕ ЭМБЕДДИНГИ И GENRE SIMILARITY
# -------------------------------------------------------------------
print("\n[2/5] Построение эмбеддингов и genre similarity...")
syn = synopsis_df[synopsis_df['MAL_ID'].isin(train_anime)].dropna(subset=['sypnopsis'])
syn = syn[syn['sypnopsis'].str.strip() != ''].reset_index(drop=True)
anime_id_list = syn['MAL_ID'].tolist()
print(f"   Аниме с текстом: {len(anime_id_list):,}")

t0 = time.time()
tfidf = TfidfVectorizer(max_features=10000, ngram_range=(1,2), sublinear_tf=True, min_df=2)
X = tfidf.fit_transform(syn['sypnopsis'])
n_comp = min(384, X.shape[1]-1, X.shape[0]-1)
svd = TruncatedSVD(n_components=n_comp, random_state=SEED)
emb = normalize(svd.fit_transform(X), norm='l2')
cos_mat = cosine_similarity(emb)
aid_to_idx = {aid: i for i, aid in enumerate(anime_id_list)}
print(f"   Текстовая модель: {emb.shape[1]}D | Время: {time.time()-t0:.2f}с")

t0 = time.time()
genre_sim = np.zeros((len(anime_id_list), len(anime_id_list)))
for i, a1 in enumerate(anime_id_list):
    g1 = anime_genres.get(a1, set())
    for j, a2 in enumerate(anime_id_list):
        if i <= j:
            g2 = anime_genres.get(a2, set())
            inter = len(g1 & g2)
            union = len(g1 | g2)
            sim = inter / union if union > 0 else 0.0
            genre_sim[i, j] = sim
            genre_sim[j, i] = sim
print(f"   Genre similarity matrix | Время: {time.time()-t0:.2f}с")

# -------------------------------------------------------------------
# 3. ПОДГОТОВКА CANDIDATE POOL И МАТРИЦ
# -------------------------------------------------------------------
print("\n[3/5] Подготовка candidate pool (top-1000 по популярности)...")
# Все аниме, у которых есть эмбеддинг и которые есть в train
valid_anime = [aid for aid in anime_id_list if aid in train_anime]
full_idx = {aid: i for i, aid in enumerate(valid_anime)}
n_full = len(valid_anime)

# Популярность на train
anime_pop = train_df.groupby('anime_id').size().to_dict()
sorted_by_pop = sorted(valid_anime, key=lambda aid: anime_pop.get(aid, 0), reverse=True)
candidate_aids = sorted_by_pop[:POOL_SIZE]
candidate_set = set(candidate_aids)
cand_indices = [full_idx[aid] for aid in candidate_aids]
n_cand = len(candidate_aids)

# Матрицы similarity для кандидатов (n_cand × n_full)
cos_cand_full = cos_mat[np.ix_(cand_indices, range(n_full))]
genre_cand_full = genre_sim[np.ix_(cand_indices, range(n_full))]
print(f"   Кандидатов: {n_cand}")

# -------------------------------------------------------------------
# 4. ОЦЕНКА
# -------------------------------------------------------------------
print("\n[4/5] Вычисление рекомендаций для всех пользователей...")
user_list = users_with_rel
user_to_idx = {uid: i for i, uid in enumerate(user_list)}
n_users = len(user_list)

# Матрица истории (user × all_anime) с весами 1 для top‑HISTORY_SIZE
hist_mat = lil_matrix((n_users, n_full), dtype=np.float32)
for uid, uidx in user_to_idx.items():
    user_data = train_df[train_df['user_id'] == uid][['anime_id', 'rating']].values
    pos = [(aid, r) for aid, r in user_data if r >= 7]
    pos.sort(key=lambda x: x[1], reverse=True)
    top_aids = [aid for aid, _ in pos[:HISTORY_SIZE]]
    for aid in top_aids:
        if aid in full_idx:
            hist_mat[uidx, full_idx[aid]] = 1.0

# Вычисление оценок (text + genre) с top-5 similarity
text_scores = np.zeros((n_users, n_cand))
genre_scores = np.zeros((n_users, n_cand))
for uidx in range(n_users):
    hist_cols = hist_mat[uidx].nonzero()[1]
    if len(hist_cols) == 0:
        continue
    sim_text = cos_cand_full[:, hist_cols]   # (n_cand, n_hist)
    sim_genre = genre_cand_full[:, hist_cols]
    k = min(5, sim_text.shape[1])
    if k > 0:
        top_text = np.partition(sim_text, -k, axis=1)[:, -k:]
        top_genre = np.partition(sim_genre, -k, axis=1)[:, -k:]
        text_scores[uidx] = np.mean(top_text, axis=1)
        genre_scores[uidx] = np.mean(top_genre, axis=1)
    else:
        text_scores[uidx] = 0.0
        genre_scores[uidx] = 0.0

combined = TEXT_WEIGHT * text_scores + GENRE_WEIGHT * genre_scores

# Нормализация min‑max по каждому пользователю
for uidx in range(n_users):
    row = combined[uidx]
    mn, mx = row.min(), row.max()
    if mx > mn:
        row = (row - mn) / (mx - mn)
    else:
        row[:] = 0.0
    combined[uidx] = row

# Исключение из кандидатов аниме, уже оценённых пользователем (история)
mask = np.zeros((n_users, n_cand), dtype=bool)
for uidx, uid in enumerate(user_list):
    user_data = train_df[train_df['user_id'] == uid][['anime_id', 'rating']].values
    all_history = set(aid for aid, _ in user_data)
    for aid in all_history:
        if aid in candidate_set:
            cand_pos = candidate_aids.index(aid)
            mask[uidx, cand_pos] = True
combined[mask] = -1e9

# -------------------------------------------------------------------
# 5. МЕТРИКИ
# -------------------------------------------------------------------
print("\n[5/5] Вычисление метрик...")
precisions = []
recalls = []
ndcgs = []

for uidx, uid in enumerate(user_list):
    relevant = user_relevant.get(uid, set())
    if len(relevant) < 2:
        continue
    scores = combined[uidx]
    top_idx = np.argsort(scores)[-K:][::-1]
    top_aids = [candidate_aids[i] for i in top_idx if scores[i] > -1e8]
    if not top_aids:
        continue
    hits = sum(1 for aid in top_aids if aid in relevant)
    prec = hits / K
    rec = hits / len(relevant)
    precisions.append(prec)
    recalls.append(rec)
    # NDCG
    dcg = 0.0
    for pos, aid in enumerate(top_aids):
        if aid in relevant:
            dcg += 1.0 / np.log2(pos + 2)
    ideal = sum(1.0 / np.log2(p + 2) for p in range(min(len(relevant), K)))
    ndcg = dcg / ideal if ideal > 0 else 0.0
    ndcgs.append(ndcg)

p_mean = np.mean(precisions)
r_mean = np.mean(recalls)
f1 = 2 * p_mean * r_mean / (p_mean + r_mean) if (p_mean + r_mean) > 0 else 0.0
ndcg_mean = np.mean(ndcgs)

# -------------------------------------------------------------------
# 6. ВЫВОД РЕЗУЛЬТАТОВ
# -------------------------------------------------------------------
print("\n" + "="*70)
print("РЕЗУЛЬТАТЫ ФИНАЛЬНОЙ ОЦЕНКИ")
print("="*70)
print(f"Пользователей в оценке: {len(precisions):,}")
print(f"\nPrecision@10 = {p_mean:.4f}")
print(f"Recall@10    = {r_mean:.4f}")
print(f"F1-score     = {f1:.4f}")
print(f"NDCG@10      = {ndcg_mean:.4f}")
print(f"\nКонфигурация:")
print(f"  - history_size = {HISTORY_SIZE}")
print(f"  - text_weight  = {TEXT_WEIGHT}  (genre = {GENRE_WEIGHT})")
print(f"  - candidate pool = top-{POOL_SIZE} (по популярности)")
print(f"  - negative signal = выключен")
print(f"  - hybrid CF = выключен")

# Сохранение в CSV
results_df = pd.DataFrame([{
    'history_size': HISTORY_SIZE,
    'text_weight': TEXT_WEIGHT,
    'genre_weight': GENRE_WEIGHT,
    'pool_size': POOL_SIZE,
    'precision@10': p_mean,
    'recall@10': r_mean,
    'f1': f1,
    'ndcg@10': ndcg_mean
}])
results_df.to_csv('final_results_best_config.csv', index=False)
print("\n   Результаты сохранены в final_results_best_config.csv")
print("="*70)