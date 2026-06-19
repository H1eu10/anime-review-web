"""
Гибридная система рекомендации аниме — SENTENCE-BERT (РЕАЛЬНАЯ МОДЕЛЬ)
Автор: Фам Минь Хиеу, МПИ-25-1
================================================================================
Отличие от предыдущих версий: текстовые эмбеддинги строятся РЕАЛЬНОЙ моделью
Sentence-BERT (all-MiniLM-L6-v2) вместо прокси TF-IDF + Truncated SVD (LSA).
Все остальные параметры зафиксированы по итогам предыдущего тюнинга:
  history_size=20, text_weight=0.70, genre_weight=0.30, pool_size=1000,
  cf_beta=0.35, negative_signal отключен, K=10, THRESH=6.

Это позволит сравнить TF-IDF+LSA-прокси с реальным семантическим эмбеддингом
и оценить, действительно ли качество представления текста — узкое место
системы (гипотеза из раздела "Направления дальнейших исследований").

ВНИМАНИЕ: для первого запуска требуется скачать модель (~90 МБ) — нужен
доступ к huggingface.co или зеркалу (hf-mirror.com для пользователей без
прямого доступа). После первого запуска модель кэшируется локально.

Установка:
  pip install sentence-transformers scikit-surprise pandas numpy scikit-learn

Запуск:
  python anime_sentence_bert_real.py
"""

import numpy as np
import pandas as pd
import warnings
import time
import gc
from collections import defaultdict
from sklearn.model_selection import train_test_split
from sklearn.metrics.pairwise import cosine_similarity
from surprise import Dataset, Reader, SVD as SurpriseSVD

warnings.filterwarnings("ignore")
SEED = 42
np.random.seed(SEED)

# -------------------------------------------------------------------
# ПАРАМЕТРЫ (зафиксированные по итогам предыдущего тюнинга)
# -------------------------------------------------------------------
HISTORY_SIZE = 20
TEXT_WEIGHT  = 0.70
GENRE_WEIGHT = 0.30
POOL_SIZE    = 1000
CF_BETA      = 0.35
K            = 10
THRESH       = 6
POS_THRESH   = 7

SVD_N_FACTORS = 150
SVD_N_EPOCHS  = 40
SVD_LR        = 0.01
SVD_REG       = 0.01

SBERT_MODEL_NAME = "all-MiniLM-L6-v2"  # та же модель, что упомянута в тексте работы
SBERT_BATCH_SIZE = 64

ANIME_CSV    = "anime.csv"
RATING_CSV   = "rating.csv"
SYNOPSIS_CSV = "anime_with_synopsis.csv"

print("="*70)
print("  HYBRID SYSTEM WITH REAL SENTENCE-BERT EMBEDDINGS")
print("="*70)
print(f"Model: {SBERT_MODEL_NAME}")
print(f"Fixed config: pool_size={POOL_SIZE}, cf_beta={CF_BETA}, "
      f"text_weight={TEXT_WEIGHT}, genre_weight={GENRE_WEIGHT}\n")

# =====================================================================
# 1. ЗАГРУЗКА И ПРЕДОБРАБОТКА
# =====================================================================
print("[1/6] Загрузка и предобработка...")
anime_df    = pd.read_csv(ANIME_CSV)
rating_df   = pd.read_csv(RATING_CSV)
synopsis_df = pd.read_csv(SYNOPSIS_CSV)
print(f"   anime.csv: {len(anime_df):,} | rating.csv: {len(rating_df):,} | synopsis: {len(synopsis_df):,}")

anime_genres = {}
for _, row in anime_df.iterrows():
    g = row['genre']
    genres = [x.strip() for x in g.split(',')] if isinstance(g, str) else []
    anime_genres[row['anime_id']] = set(genres)

df = rating_df[rating_df['rating'] != -1].copy()
active_users = df['user_id'].value_counts()[lambda x: x >= 30].index
df = df[df['user_id'].isin(active_users)]
popular_anime = df['anime_id'].value_counts()[lambda x: x >= 50].index
df = df[df['anime_id'].isin(popular_anime)]
print(f"   После фильтрации: {len(df):,} записей | {df['user_id'].nunique():,} users | {df['anime_id'].nunique():,} anime")

train_df, test_df = train_test_split(df, test_size=0.20, random_state=SEED)
train_users = set(train_df['user_id'])
train_anime = set(train_df['anime_id'])
test_df = test_df[test_df['user_id'].isin(train_users) & test_df['anime_id'].isin(train_anime)]
print(f"   Train: {len(train_df):,} | Test: {len(test_df):,}")

user_relevant = defaultdict(set)
for _, row in test_df.iterrows():
    if row['rating'] >= THRESH:
        user_relevant[row['user_id']].add(row['anime_id'])

users_with_rel = [u for u in user_relevant if len(user_relevant[u]) >= 2]
print(f"   Пользователей для оценки (>=2 relevant): {len(users_with_rel):,}")

# =====================================================================
# 2. РЕАЛЬНЫЕ SENTENCE-BERT ЭМБЕДДИНГИ + GENRE SIMILARITY
# =====================================================================
print(f"\n[2/6] Кодирование синопсисов моделью {SBERT_MODEL_NAME}...")
syn = synopsis_df[synopsis_df['MAL_ID'].isin(train_anime)].dropna(subset=['sypnopsis'])
syn = syn[syn['sypnopsis'].str.strip() != ''].reset_index(drop=True)
anime_id_list = syn['MAL_ID'].tolist()
print(f"   Аниме с текстом: {len(anime_id_list):,}")

from sentence_transformers import SentenceTransformer

t0 = time.time()
model = SentenceTransformer(SBERT_MODEL_NAME)
embeddings = model.encode(
    syn['sypnopsis'].tolist(),
    batch_size=SBERT_BATCH_SIZE,
    show_progress_bar=True,
    normalize_embeddings=True,   # L2-нормализация на выходе модели
    convert_to_numpy=True,
)
embeddings = embeddings.astype(np.float32)
sbert_time = time.time() - t0
print(f"   Sentence-BERT эмбеддинги: {embeddings.shape[1]}D | Время: {sbert_time:.2f}с")

cos_mat = cosine_similarity(embeddings).astype(np.float32)
del embeddings, model
gc.collect()

t0 = time.time()
n_anime = len(anime_id_list)
genre_sets = [anime_genres.get(a, set()) for a in anime_id_list]
genre_sim = np.zeros((n_anime, n_anime), dtype=np.float32)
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
# 3. CANDIDATE POOL (pool_size=1000, по популярности)
# =====================================================================
print(f"\n[3/6] Подготовка candidate pool (top-{POOL_SIZE} по популярности)...")
valid_anime = [aid for aid in anime_id_list if aid in train_anime]
full_idx = {aid: i for i, aid in enumerate(valid_anime)}
n_full = len(valid_anime)

anime_pop = train_df.groupby('anime_id').size().to_dict()
sorted_by_pop = sorted(valid_anime, key=lambda aid: anime_pop.get(aid, 0), reverse=True)
candidate_aids = sorted_by_pop[:POOL_SIZE]
cand_indices = [full_idx[aid] for aid in candidate_aids]
n_cand = len(candidate_aids)
aid_to_cand_pos = {aid: i for i, aid in enumerate(candidate_aids)}

cos_cand_full   = cos_mat[np.ix_(cand_indices, range(n_full))]
genre_cand_full = genre_sim[np.ix_(cand_indices, range(n_full))]
print(f"   Кандидатов: {n_cand}")
del cos_mat, genre_sim
gc.collect()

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
print(f"   SVD обучен за {time.time()-t0:.1f}с")

pu, qi = svd_model.pu.astype(np.float32), svd_model.qi.astype(np.float32)
bu, bi = svd_model.bu.astype(np.float32), svd_model.bi.astype(np.float32)
mu = svd_model.trainset.global_mean
uid_map = svd_model.trainset._raw2inner_id_users
iid_map = svd_model.trainset._raw2inner_id_items

cand_inner = np.array([iid_map.get(aid, -1) for aid in candidate_aids])
valid_cand_mask = cand_inner >= 0
Qi_cand = np.zeros((n_cand, qi.shape[1]), dtype=np.float32)
Bi_cand = np.zeros(n_cand, dtype=np.float32)
Qi_cand[valid_cand_mask] = qi[cand_inner[valid_cand_mask]]
Bi_cand[valid_cand_mask] = bi[cand_inner[valid_cand_mask]]

del svd_model, trainset, qi, bi, cand_inner, valid_cand_mask
gc.collect()

# =====================================================================
# 5. ИСТОРИЯ, СХОДСТВА, CF-SCORES, RELEVANT MASK
# =====================================================================
print("\n[5/6] Вычисление text/genre сходств и CF-scores...")
t0 = time.time()

user_list = users_with_rel
user_to_idx = {uid: i for i, uid in enumerate(user_list)}
n_users = len(user_list)

text_scores  = np.zeros((n_users, n_cand), dtype=np.float32)
genre_scores = np.zeros((n_users, n_cand), dtype=np.float32)
mask         = np.zeros((n_users, n_cand), dtype=bool)
relevant_mat = np.zeros((n_users, n_cand), dtype=bool)
relevant_counts = np.zeros(n_users, dtype=np.int64)

grouped = train_df.groupby('user_id')[['anime_id', 'rating']]

Pu_all = np.zeros((n_users, pu.shape[1]), dtype=np.float32)
Bu_all = np.zeros(n_users, dtype=np.float32)
for uid, uidx in user_to_idx.items():
    inner_u = uid_map.get(uid)
    if inner_u is not None:
        Pu_all[uidx] = pu[inner_u]
        Bu_all[uidx] = bu[inner_u]

cf_raw = (mu + Bu_all[:, None] + Bi_cand[None, :] + Pu_all @ Qi_cand.T).astype(np.float32)
del pu, Qi_cand, Pu_all, Bu_all, bu, Bi_cand
gc.collect()

for uid, uidx in user_to_idx.items():
    rel = user_relevant.get(uid, set())
    relevant_counts[uidx] = len(rel)
    for aid in rel:
        cpos = aid_to_cand_pos.get(aid)
        if cpos is not None:
            relevant_mat[uidx, cpos] = True

n_progress = max(1, n_users // 5)
for uid, uidx in user_to_idx.items():
    try:
        udata = grouped.get_group(uid).values
    except KeyError:
        udata = np.empty((0, 2))

    pos = [(int(a), r) for a, r in udata if r >= POS_THRESH]
    pos.sort(key=lambda x: x[1], reverse=True)
    pos_aids = [a for a, _ in pos[:HISTORY_SIZE]]
    pos_idx = [full_idx[a] for a in pos_aids if a in full_idx]

    if pos_idx:
        sim_t = cos_cand_full[:, pos_idx]
        sim_g = genre_cand_full[:, pos_idx]
        k = min(5, sim_t.shape[1])
        top_t = np.partition(sim_t, -k, axis=1)[:, -k:]
        top_g = np.partition(sim_g, -k, axis=1)[:, -k:]
        text_scores[uidx]  = top_t.mean(axis=1)
        genre_scores[uidx] = top_g.mean(axis=1)

    for a, _r in udata:
        cpos = aid_to_cand_pos.get(int(a))
        if cpos is not None:
            mask[uidx, cpos] = True

    if (uidx + 1) % n_progress == 0:
        print(f"   ... {uidx+1:,}/{n_users:,} ({time.time()-t0:.1f}с)")

del cos_cand_full, genre_cand_full
gc.collect()
print(f"   Готово за {time.time()-t0:.1f}с")

# =====================================================================
# 6. ИТОГОВАЯ ОЦЕНКА (minmax-нормализация, подтверждённая как лучшая)
# =====================================================================
print("\n[6/6] Вычисление метрик (Precision@10, Recall@10, F1, NDCG@10)...")

def minmax_per_user(arr):
    mn = arr.min(axis=1, keepdims=True)
    mx = arr.max(axis=1, keepdims=True)
    rng = mx - mn
    out = np.zeros_like(arr, dtype=np.float32)
    nz = (rng[:, 0] > 0)
    out[nz] = (arr[nz] - mn[nz]) / rng[nz]
    return out

raw_pos = TEXT_WEIGHT * text_scores + GENRE_WEIGHT * genre_scores
norm_pos = minmax_per_user(raw_pos)
norm_cf  = minmax_per_user(cf_raw)
del text_scores, genre_scores, raw_pos, cf_raw
gc.collect()

discount = 1.0 / np.log2(np.arange(K) + 2)
idcg = np.array([
    discount[:min(rc, K)].sum() if rc > 0 else 1.0
    for rc in relevant_counts
])

final = norm_pos * (1 - CF_BETA)
final += norm_cf * CF_BETA
final[mask] = -1e9

topk_idx = np.argpartition(-final, K - 1, axis=1)[:, :K]
topk_scores = np.take_along_axis(final, topk_idx, axis=1)
order = np.argsort(-topk_scores, axis=1)
topk_idx_sorted = np.take_along_axis(topk_idx, order, axis=1)

hits = np.take_along_axis(relevant_mat, topk_idx_sorted, axis=1)

precision = hits.sum(axis=1) / K
recall = hits.sum(axis=1) / np.maximum(relevant_counts, 1)
dcg = (hits * discount[None, :]).sum(axis=1)
ndcg = dcg / idcg

p_mean, r_mean, ndcg_mean = precision.mean(), recall.mean(), ndcg.mean()
f1 = 2 * p_mean * r_mean / (p_mean + r_mean) if (p_mean + r_mean) > 0 else 0.0

print("\n" + "="*70)
print("РЕЗУЛЬТАТЫ С РЕАЛЬНЫМ SENTENCE-BERT")
print("="*70)
print(f"Precision@10 = {p_mean:.4f}")
print(f"Recall@10    = {r_mean:.4f}")
print(f"F1-score     = {f1:.4f}")
print(f"NDCG@10      = {ndcg_mean:.4f}")
print(f"\nВремя кодирования Sentence-BERT: {sbert_time:.2f}с "
      f"(для {len(anime_id_list):,} синопсисов)")

print("\n" + "-"*70)
print("СРАВНЕНИЕ С TF-IDF+LSA ПРОКСИ (предыдущий FINAL результат)")
print("-"*70)
print(f"{'Метрика':<15}{'TF-IDF+LSA':>15}{'Sentence-BERT':>18}{'Изменение':>15}")
prev = {'precision@10': 0.1514, 'recall@10': 0.0797, 'f1': 0.1044, 'ndcg@10': 0.1861}
curr = {'precision@10': p_mean, 'recall@10': r_mean, 'f1': f1, 'ndcg@10': ndcg_mean}
for key, label in [('precision@10','Precision@10'),('recall@10','Recall@10'),
                    ('f1','F1-score'),('ndcg@10','NDCG@10')]:
    change = (curr[key]-prev[key])/prev[key]*100 if prev[key] > 0 else 0
    print(f"{label:<15}{prev[key]:>15.4f}{curr[key]:>18.4f}{change:>14.1f}%")

results_df = pd.DataFrame([{
    'model': SBERT_MODEL_NAME,
    'precision@10': p_mean, 'recall@10': r_mean,
    'f1': f1, 'ndcg@10': ndcg_mean,
    'encode_time_sec': sbert_time,
    'embedding_dim': 384,
}])
results_df.to_csv('sentence_bert_results.csv', index=False)
print("\nРезультаты сохранены в sentence_bert_results.csv")
print("="*70)
