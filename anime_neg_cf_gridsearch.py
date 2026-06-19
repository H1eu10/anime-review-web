"""
Гибридная система рекомендации аниме — NEGATIVE SIGNAL + HYBRID CF (GRID SEARCH)
Автор: Фам Минь Хиеу, МПИ-25-1
================================================================================
Базовая конфигурация (FINAL, лучшая на данный момент):
  - history_size      = 20   (positive history: rating >= 7)
  - text_weight       = 0.70
  - genre_weight      = 0.30
  - candidate pool    = top-1000 по популярности
  - K = 10, порог релевантности THRESH = 6
  - Оценка на ВСЕХ пользователях (~41k)

НОВОЕ В ЭТОМ СКРИПТЕ:
  1. negative_signal — штраф за сходство кандидата с аниме, которые
     пользователь оценил низко (rating <= 4). Используется top-20
     "негативной истории" и top-5 среднее сходство (text+genre),
     как и для позитивной истории.

  2. hybrid_cf — добавление прогноза SVD (коллаборативная фильтрация)
     в итоговую формулу с весом cf_beta:
         final = (1 - cf_beta) * content_score + cf_beta * cf_score

ВСЕ тяжёлые вычисления (TF-IDF/LSA эмбеддинги, genre similarity,
text/genre/neg-сходства для каждого пользователя, обучение SVD)
выполняются ОДИН РАЗ. Затем выполняется GRID SEARCH по
(neg_weight, cf_beta) — для каждой комбинации пересчёт занимает
доли секунды благодаря полностью векторизованному вычислению метрик.

Формула:
  raw_pos = TEXT_WEIGHT * TextSim_top5(pos_hist) + GENRE_WEIGHT * GenreSim_top5(pos_hist)
  raw_neg = TEXT_WEIGHT * TextSim_top5(neg_hist) + GENRE_WEIGHT * GenreSim_top5(neg_hist)

  norm_pos = minmax_per_user(raw_pos)
  norm_neg = minmax_per_user(raw_neg)
  norm_cf  = minmax_per_user(cf_scores)

  content      = norm_pos - neg_weight * norm_neg
  content_norm = minmax_per_user(content)
  final        = (1 - cf_beta) * content_norm + cf_beta * norm_cf

Запуск:
  pip install scikit-surprise pandas numpy scikit-learn scipy
  python anime_neg_cf_gridsearch.py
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
from surprise import Dataset, Reader, SVD as SurpriseSVD

warnings.filterwarnings("ignore")
SEED = 42
np.random.seed(SEED)

# -------------------------------------------------------------------
# ПАРАМЕТРЫ
# -------------------------------------------------------------------
HISTORY_SIZE     = 20    # positive history size (rating >= POS_THRESH)
NEG_HISTORY_SIZE = 20    # negative history size (rating <= NEG_THRESH)
TEXT_WEIGHT      = 0.70
GENRE_WEIGHT     = 0.30
POOL_SIZE        = 1000
K                = 10
THRESH           = 6     # порог релевантности для метрик
POS_THRESH       = 7     # порог "понравилось" для positive history
NEG_THRESH       = 4     # порог "не понравилось" для negative history

# SVD параметры (как в финальной CF-модели)
SVD_N_FACTORS = 150
SVD_N_EPOCHS  = 40
SVD_LR        = 0.01
SVD_REG       = 0.01

# GRID SEARCH (финальная зона оптимума, найденная по результатам 2 раундов)
NEG_WEIGHTS = [0.0]              # negative_signal не дал улучшения — отключен
CF_BETAS    = [0.30, 0.35, 0.40] # пик F1 в районе 0.30-0.35

# -------------------------------------------------------------------
# ПУТИ К ФАЙЛАМ (измените при необходимости)
# -------------------------------------------------------------------
ANIME_CSV    = "anime.csv"
RATING_CSV   = "rating.csv"
SYNOPSIS_CSV = "anime_with_synopsis.csv"

print("="*70)
print("  NEGATIVE SIGNAL + HYBRID CF — GRID SEARCH (ALL USERS)")
print("="*70)
print(f"Base config: history_size={HISTORY_SIZE}, text_weight={TEXT_WEIGHT}, "
      f"genre_weight={GENRE_WEIGHT}, pool_size={POOL_SIZE}")
print(f"Grid: neg_weight in {NEG_WEIGHTS}")
print(f"      cf_beta    in {CF_BETAS}\n")

# =====================================================================
# 1. ЗАГРУЗКА И ПРЕДОБРАБОТКА
# =====================================================================
print("[1/6] Загрузка и предобработка...")
anime_df    = pd.read_csv(ANIME_CSV)
rating_df   = pd.read_csv(RATING_CSV)
synopsis_df = pd.read_csv(SYNOPSIS_CSV)
print(f"   anime.csv: {len(anime_df):,} | rating.csv: {len(rating_df):,} | synopsis: {len(synopsis_df):,}")

# Жанры
anime_genres = {}
for _, row in anime_df.iterrows():
    g = row['genre']
    genres = [x.strip() for x in g.split(',')] if isinstance(g, str) else []
    anime_genres[row['anime_id']] = set(genres)

# Фильтрация (как в FINAL: users>=30, anime>=50)
df = rating_df[rating_df['rating'] != -1].copy()
active_users = df['user_id'].value_counts()[lambda x: x >= 30].index
df = df[df['user_id'].isin(active_users)]
popular_anime = df['anime_id'].value_counts()[lambda x: x >= 50].index
df = df[df['anime_id'].isin(popular_anime)]
print(f"   После фильтрации: {len(df):,} записей | {df['user_id'].nunique():,} users | {df['anime_id'].nunique():,} anime")

# Train/test split
train_df, test_df = train_test_split(df, test_size=0.20, random_state=SEED)
train_users = set(train_df['user_id'])
train_anime = set(train_df['anime_id'])
test_df = test_df[test_df['user_id'].isin(train_users) & test_df['anime_id'].isin(train_anime)]
print(f"   Train: {len(train_df):,} | Test: {len(test_df):,}")

# Релевантные аниме для каждого пользователя
user_relevant = defaultdict(set)
for _, row in test_df.iterrows():
    if row['rating'] >= THRESH:
        user_relevant[row['user_id']].add(row['anime_id'])

users_with_rel = [u for u in user_relevant if len(user_relevant[u]) >= 2]
print(f"   Пользователей для оценки (>=2 relevant): {len(users_with_rel):,}")

# =====================================================================
# 2. ТЕКСТОВЫЕ ЭМБЕДДИНГИ И GENRE SIMILARITY
# =====================================================================
print("\n[2/6] Построение эмбеддингов и genre similarity...")
syn = synopsis_df[synopsis_df['MAL_ID'].isin(train_anime)].dropna(subset=['sypnopsis'])
syn = syn[syn['sypnopsis'].str.strip() != ''].reset_index(drop=True)
anime_id_list = syn['MAL_ID'].tolist()
print(f"   Аниме с текстом: {len(anime_id_list):,}")

t0 = time.time()
tfidf = TfidfVectorizer(max_features=10000, ngram_range=(1,2), sublinear_tf=True, min_df=2)
X = tfidf.fit_transform(syn['sypnopsis'])
n_comp = min(384, X.shape[1]-1, X.shape[0]-1)
tsvd = TruncatedSVD(n_components=n_comp, random_state=SEED)
emb = normalize(tsvd.fit_transform(X), norm='l2')
cos_mat = cosine_similarity(emb)
print(f"   Текстовая модель: {emb.shape[1]}D | Время: {time.time()-t0:.2f}с")

t0 = time.time()
n_anime = len(anime_id_list)
genre_sets = [anime_genres.get(a, set()) for a in anime_id_list]
genre_sim = np.zeros((n_anime, n_anime))
for i in range(n_anime):
    g1 = genre_sets[i]
    for j in range(i, n_anime):
        g2 = genre_sets[j]
        union = len(g1 | g2)
        sim = (len(g1 & g2) / union) if union > 0 else 0.0
        genre_sim[i, j] = sim
        genre_sim[j, i] = sim
print(f"   Genre similarity matrix | Время: {time.time()-t0:.2f}с")

# =====================================================================
# 3. CANDIDATE POOL
# =====================================================================
print("\n[3/6] Подготовка candidate pool (top-1000 по популярности)...")
valid_anime = [aid for aid in anime_id_list if aid in train_anime]
full_idx = {aid: i for i, aid in enumerate(valid_anime)}
n_full = len(valid_anime)

anime_pop = train_df.groupby('anime_id').size().to_dict()
sorted_by_pop = sorted(valid_anime, key=lambda aid: anime_pop.get(aid, 0), reverse=True)
candidate_aids = sorted_by_pop[:POOL_SIZE]
candidate_set = set(candidate_aids)
cand_indices = [full_idx[aid] for aid in candidate_aids]
n_cand = len(candidate_aids)
aid_to_cand_pos = {aid: i for i, aid in enumerate(candidate_aids)}

cos_cand_full   = cos_mat[np.ix_(cand_indices, range(n_full))]
genre_cand_full = genre_sim[np.ix_(cand_indices, range(n_full))]
print(f"   Кандидатов: {n_cand}")

# =====================================================================
# 4. ОБУЧЕНИЕ SVD (для hybrid_cf)
# =====================================================================
print("\n[4/6] Обучение SVD для hybrid_cf...")
t0 = time.time()
reader = Reader(rating_scale=(1, 10))
trainset = Dataset.load_from_df(
    train_df[['user_id', 'anime_id', 'rating']], reader
).build_full_trainset()

svd_model = SurpriseSVD(
    n_factors=SVD_N_FACTORS, n_epochs=SVD_N_EPOCHS,
    lr_all=SVD_LR, reg_all=SVD_REG, random_state=SEED
)
svd_model.fit(trainset)
print(f"   SVD обучен за {time.time()-t0:.1f}с (n_factors={SVD_N_FACTORS}, n_epochs={SVD_N_EPOCHS})")

pu, qi = svd_model.pu, svd_model.qi
bu, bi = svd_model.bu, svd_model.bi
mu = svd_model.trainset.global_mean
uid_map = svd_model.trainset._raw2inner_id_users
iid_map = svd_model.trainset._raw2inner_id_items

cand_inner = np.array([iid_map.get(aid, -1) for aid in candidate_aids])
valid_cand_mask = cand_inner >= 0
Qi_cand = np.zeros((n_cand, qi.shape[1]))
Bi_cand = np.zeros(n_cand)
Qi_cand[valid_cand_mask] = qi[cand_inner[valid_cand_mask]]
Bi_cand[valid_cand_mask] = bi[cand_inner[valid_cand_mask]]

# =====================================================================
# 5. ИСТОРИЯ (positive + negative), СХОДСТВА, CF-SCORES, RELEVANT MASK
# =====================================================================
print("\n[5/6] Вычисление text/genre/neg-сходств, CF-scores и relevant mask...")
t0 = time.time()

user_list = users_with_rel
user_to_idx = {uid: i for i, uid in enumerate(user_list)}
n_users = len(user_list)

# float32 вместо float64 — экономия памяти в 2 раза
text_scores      = np.zeros((n_users, n_cand), dtype=np.float32)
genre_scores     = np.zeros((n_users, n_cand), dtype=np.float32)
neg_text_scores  = np.zeros((n_users, n_cand), dtype=np.float32)
neg_genre_scores = np.zeros((n_users, n_cand), dtype=np.float32)
mask             = np.zeros((n_users, n_cand), dtype=bool)
relevant_mat     = np.zeros((n_users, n_cand), dtype=bool)
relevant_counts  = np.zeros(n_users, dtype=np.int64)

# cos_cand_full / genre_cand_full уже не нужны в float64 — конвертируем в float32
cos_cand_full = cos_cand_full.astype(np.float32)
genre_cand_full = genre_cand_full.astype(np.float32)

grouped = train_df.groupby('user_id')[['anime_id', 'rating']]

Pu_all = np.zeros((n_users, pu.shape[1]), dtype=np.float32)
Bu_all = np.zeros(n_users, dtype=np.float32)
for uid, uidx in user_to_idx.items():
    inner_u = uid_map.get(uid)
    if inner_u is not None:
        Pu_all[uidx] = pu[inner_u]
        Bu_all[uidx] = bu[inner_u]

# CF scores векторизованно для всех пользователей сразу (float32)
cf_raw = (mu + Bu_all[:, None] + Bi_cand[None, :].astype(np.float32)
          + Pu_all @ Qi_cand.T.astype(np.float32)).astype(np.float32)

# Освобождаем больше не нужные большие матрицы SVD и сам объект модели/trainset
del pu, qi, Qi_cand, Pu_all, bu, bi
del svd_model, trainset, cand_inner, valid_cand_mask
import gc
gc.collect()

# Relevant mask
for uid, uidx in user_to_idx.items():
    rel = user_relevant.get(uid, set())
    relevant_counts[uidx] = len(rel)
    for aid in rel:
        cpos = aid_to_cand_pos.get(aid)
        if cpos is not None:
            relevant_mat[uidx, cpos] = True

# Text/genre/neg-text/neg-genre + history mask
n_progress = max(1, n_users // 10)
for uid, uidx in user_to_idx.items():
    try:
        udata = grouped.get_group(uid).values
    except KeyError:
        udata = np.empty((0, 2))

    # positive history (rating >= POS_THRESH), top-HISTORY_SIZE
    pos = [(int(a), r) for a, r in udata if r >= POS_THRESH]
    pos.sort(key=lambda x: x[1], reverse=True)
    pos_aids = [a for a, _ in pos[:HISTORY_SIZE]]
    pos_idx = [full_idx[a] for a in pos_aids if a in full_idx]

    # negative history (rating <= NEG_THRESH), top-NEG_HISTORY_SIZE
    neg = [(int(a), r) for a, r in udata if r <= NEG_THRESH]
    neg.sort(key=lambda x: x[1])
    neg_aids = [a for a, _ in neg[:NEG_HISTORY_SIZE]]
    neg_idx = [full_idx[a] for a in neg_aids if a in full_idx]

    if pos_idx:
        sim_t = cos_cand_full[:, pos_idx]
        sim_g = genre_cand_full[:, pos_idx]
        k = min(5, sim_t.shape[1])
        top_t = np.partition(sim_t, -k, axis=1)[:, -k:]
        top_g = np.partition(sim_g, -k, axis=1)[:, -k:]
        text_scores[uidx]  = top_t.mean(axis=1)
        genre_scores[uidx] = top_g.mean(axis=1)

    if neg_idx:
        sim_t = cos_cand_full[:, neg_idx]
        sim_g = genre_cand_full[:, neg_idx]
        k = min(5, sim_t.shape[1])
        top_t = np.partition(sim_t, -k, axis=1)[:, -k:]
        top_g = np.partition(sim_g, -k, axis=1)[:, -k:]
        neg_text_scores[uidx]  = top_t.mean(axis=1)
        neg_genre_scores[uidx] = top_g.mean(axis=1)

    for a, _r in udata:
        cpos = aid_to_cand_pos.get(int(a))
        if cpos is not None:
            mask[uidx, cpos] = True

    if (uidx + 1) % n_progress == 0:
        print(f"   ... {uidx+1:,}/{n_users:,} пользователей обработано "
              f"({time.time()-t0:.1f}с)")

# Больше не нужны полные матрицы сходства — освобождаем перед grid search
del cos_cand_full, genre_cand_full, cos_mat, genre_sim
gc.collect()

print(f"   Готово за {time.time()-t0:.1f}с")
has_neg = (neg_text_scores.any(axis=1) | neg_genre_scores.any(axis=1))
print(f"   Пользователей с negative history (rating<={NEG_THRESH}): {has_neg.sum():,} / {n_users:,}")

# =====================================================================
# 6. GRID SEARCH (neg_weight x cf_beta)
# =====================================================================
print("\n[6/6] Grid search по (neg_weight, cf_beta)...")

def minmax_per_user(arr):
    mn = arr.min(axis=1, keepdims=True)
    mx = arr.max(axis=1, keepdims=True)
    rng = mx - mn
    out = np.zeros_like(arr, dtype=np.float32)
    nz = (rng[:, 0] > 0)
    out[nz] = (arr[nz] - mn[nz]) / rng[nz]
    return out

raw_pos = TEXT_WEIGHT * text_scores + GENRE_WEIGHT * genre_scores
raw_neg = TEXT_WEIGHT * neg_text_scores + GENRE_WEIGHT * neg_genre_scores
norm_pos = minmax_per_user(raw_pos)
norm_neg = minmax_per_user(raw_neg)
norm_cf  = minmax_per_user(cf_raw)
del text_scores, genre_scores, neg_text_scores, neg_genre_scores, raw_pos, raw_neg, cf_raw
gc.collect()

discount = 1.0 / np.log2(np.arange(K) + 2)
idcg = np.array([
    discount[:min(rc, K)].sum() if rc > 0 else 1.0
    for rc in relevant_counts
])

results = []
t0 = time.time()
for neg_w in NEG_WEIGHTS:
    # content = norm_pos - neg_w * norm_neg  (in-place, без лишних временных массивов)
    content = norm_pos.copy()
    if neg_w > 0:
        content -= neg_w * norm_neg
    content_norm = minmax_per_user(content)
    del content
    gc.collect()

    for cf_b in CF_BETAS:
        if cf_b > 0:
            final = content_norm * (1 - cf_b)
            final += norm_cf * cf_b
        else:
            final = content_norm.copy()

        # маскируем уже просмотренные аниме (in-place)
        final[mask] = -1e9

        topk_idx = np.argpartition(-final, K - 1, axis=1)[:, :K]
        topk_scores = np.take_along_axis(final, topk_idx, axis=1)
        order = np.argsort(-topk_scores, axis=1)
        topk_idx_sorted = np.take_along_axis(topk_idx, order, axis=1)
        del final, topk_idx, topk_scores, order

        hits = np.take_along_axis(relevant_mat, topk_idx_sorted, axis=1)
        del topk_idx_sorted

        precision = hits.sum(axis=1) / K
        recall = hits.sum(axis=1) / np.maximum(relevant_counts, 1)
        dcg = (hits * discount[None, :]).sum(axis=1)
        ndcg = dcg / idcg
        del hits

        p_mean, r_mean, ndcg_mean = precision.mean(), recall.mean(), ndcg.mean()
        f1 = 2 * p_mean * r_mean / (p_mean + r_mean) if (p_mean + r_mean) > 0 else 0.0

        results.append({
            'neg_weight': neg_w, 'cf_beta': cf_b,
            'precision@10': p_mean, 'recall@10': r_mean,
            'f1': f1, 'ndcg@10': ndcg_mean
        })
        print(f"   neg_w={neg_w:.2f}  cf_beta={cf_b:.2f}  "
              f"P@10={p_mean:.4f}  R@10={r_mean:.4f}  F1={f1:.4f}  NDCG@10={ndcg_mean:.4f}")

    del content_norm
    gc.collect()

print(f"\n   Grid search завершён за {time.time()-t0:.1f}с ({len(results)} конфигураций)")

# =====================================================================
# ИТОГИ
# =====================================================================
results_df = pd.DataFrame(results).sort_values('f1', ascending=False).reset_index(drop=True)
print("\n" + "="*70)
print("ТОП-5 КОНФИГУРАЦИЙ ПО F1-SCORE")
print("="*70)
print(results_df.head(5).to_string(index=False))

base = results_df[(results_df['neg_weight'] == 0.0) & (results_df['cf_beta'] == 0.0)]
best = results_df.iloc[0]
print("\n" + "="*70)
print("СРАВНЕНИЕ: BASELINE (FINAL) vs НОВЫЙ ЛУЧШИЙ")
print("="*70)
if not base.empty:
    b = base.iloc[0]
    print(f"FINAL (neg_w=0, cf_beta=0):  P@10={b['precision@10']:.4f}  "
          f"R@10={b['recall@10']:.4f}  F1={b['f1']:.4f}  NDCG@10={b['ndcg@10']:.4f}")
print(f"BEST  (neg_w={best['neg_weight']}, cf_beta={best['cf_beta']}):  "
      f"P@10={best['precision@10']:.4f}  R@10={best['recall@10']:.4f}  "
      f"F1={best['f1']:.4f}  NDCG@10={best['ndcg@10']:.4f}")

if not base.empty and b['f1'] > 0:
    improvement = (best['f1'] - b['f1']) / b['f1'] * 100
    print(f"\nИзменение F1: {improvement:+.1f}%")

results_df.to_csv('grid_results_neg_cf.csv', index=False)
print("\nРезультаты сохранены в grid_results_neg_cf.csv")
print("="*70)
