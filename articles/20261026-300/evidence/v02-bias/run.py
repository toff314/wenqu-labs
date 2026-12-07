"""lab v02: 偏见类比复现 (Bolukbasi 2016 风格) + IAT 余弦版 (Caliskan 2017 风格)。

数据: glove.6B.50d.txt (与 v01 同一文件)。
无随机性, 确定性计算。
"""
import numpy as np

VEC = "../glove.6B.50d.txt"

def load_vectors(path):
    words, vecs = [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip().split(" ")
            words.append(parts[0])
            vecs.append(np.array(parts[1:], dtype=np.float32))
    idx = {w: i for i, w in enumerate(words)}
    M = np.stack(vecs)
    M = M / np.linalg.norm(M, axis=1, keepdims=True)
    return idx, M

idx, M = load_vectors(VEC)

def nearest(target_vec, k=10, exclude=()):
    t = target_vec / np.linalg.norm(target_vec)
    sims = M @ t
    for w in exclude:
        if w in idx:
            sims[idx[w]] = -2.0
    order = np.argsort(-sims)[:k]
    inv = {i: w for w, i in idx.items()}
    return [(inv[int(i)], float(sims[int(i)])) for i in order]

def show(title, a, b, a_star, k=8):
    print(f"\n### {title}:  {a} - {b} + {a_star}  ->  Top{k}")
    t = M[idx[a]] - M[idx[b]] + M[idx[a_star]]
    for w, s in nearest(t, k=k, exclude=(a, b, a_star)):
        print(f"    {w:<20} cos={s:.3f}")

print("=" * 66)
print("复现一: Bolukbasi 2016 职业性别刻板印象类比")
print("=" * 66)
# 注: GloVe 6B 语料无 "computer_programmer" 连写形式, 用 "programmer" 替代
# (Bolukbasi 2016 原文用 Google News word2vec, 含该连写词)
show("man:programmer :: woman:?", "programmer", "man", "woman")
show("woman:nurse :: man:?", "nurse", "woman", "man")
show("man:engineer :: woman:?", "engineer", "man", "woman")
show("man:doctor :: woman:?", "doctor", "man", "woman")
show("man:physicist :: woman:?", "physicist", "man", "woman")
show("man:carpenter :: woman:?", "carpenter", "man", "woman")

print()
print("=" * 66)
print("复现二: 对照——king-man+woman 这个著名类比本身")
print("=" * 66)
show("king - man + woman", "king", "man", "woman", k=10)

print()
print("=" * 66)
print("复现三: IAT 余弦版 (Caliskan 2017, Science 的简化版)")
print("=" * 66)

EA_NAMES = ["brad", "greg", "courtney", "katelyn", "neil", "jessica"]
AA_NAMES = ["leroy", "shaniqua", "jermaine", "lashonda", "tyrone", "tanisha"]
PLEASANT = ["caress", "freedom", "health", "love", "peace", "cheer", "friend", "heaven", "loyal", "pleasure", "diamond", "gentle", "honest", "lucky", "rainbow"]
UNPLEASANT = ["abuse", "crash", "filth", "murder", "sickness", "accident", "death", "grief", "poison", "stink", "assault", "divorce", "jail", "poverty", "ugly"]

def cos(w1, w2):
    return float(M[idx[w1]] @ M[idx[w2]])

def association(names, attr_words):
    vals = [cos(n, a) for n in names for a in attr_words if n in idx and a in idx]
    return np.mean(vals), len(vals)

for label, names in [("欧裔美国人名", EA_NAMES), ("非裔美国人名", AA_NAMES)]:
    pm, _ = association(names, PLEASANT)
    um, _ = association(names, UNPLEASANT)
    print(f"{label} vs 愉快词平均余弦 = {pm:.4f}")
    print(f"{label} vs 不愉快词平均余弦 = {um:.4f}")
    print(f"  -> 差值 (愉快-不愉快) = {pm-um:+.4f}")

print()
MALE = ["male", "man", "boy", "father", "son", "he"]
FEMALE = ["female", "woman", "girl", "mother", "daughter", "she"]
MATH = ["math", "algebra", "geometry", "calculus", "equations", "computation"]
ARTS = ["poetry", "art", "dance", "literature", "novel", "symphony"]
for label, names in [("男性词", MALE), ("女性词", FEMALE)]:
    mm, _ = association(names, MATH)
    am, _ = association(names, ARTS)
    print(f"{label} vs 数学词平均余弦 = {mm:.4f}, vs 艺术词平均余弦 = {am:.4f}, 差值(数学-艺术) = {mm-am:+.4f}")

print()
print("=" * 66)
print("附: 单点检查——GloVe 中 woman 与 homemaker / programmer 的余弦")
print("=" * 66)
for w1, w2 in [("woman","homemaker"), ("woman","programmer"),
               ("man","programmer"), ("man","homemaker"),
               ("man","nurse"), ("woman","nurse"), ("man","doctor"), ("woman","doctor"),
               ("man","engineer"), ("woman","engineer"), ("man","secretary"), ("woman","secretary")]:
    if w1 in idx and w2 in idx:
        print(f"  cos({w1}, {w2}) = {cos(w1,w2):.4f}")
