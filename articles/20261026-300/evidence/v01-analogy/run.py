"""lab v01: GloVe 50d 上的类比任务分组准确率 + 自指失败复现。

数据: glove.6B.50d.txt (GloVe, Wikipedia 2014 + Gigaword 5, 40 万词, 50 维)
方法: 3CosAdd  (b* = argmax cos(x, b-a+a*))
     两种设置: exclude_input=False (原 Mikolov 设置) / True (排除 3 个输入词)
固定随机种子: 无随机性 (确定性枚举)。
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
    M = M / np.linalg.norm(M, axis=1, keepdims=True)  # 单位化, 点积=余弦
    return idx, M

idx, M = load_vectors(VEC)
print(f"词汇量: {len(idx)}, 维度: {M.shape[1]}")

def cos_sim_rows(i, j):
    return float(M[i] @ M[j])

def analogy(a, b, a_star, exclude_input):
    """a:b :: a*:?  ->  target = b - a + a*"""
    ia, ib, ias = idx[a], idx[b], idx[a_star]
    t = M[ib] - M[ia] + M[ias]
    t = t / np.linalg.norm(t)
    sims = M @ t
    if exclude_input:
        for i in (ia, ib, ias):
            sims[i] = -2.0
    order = np.argsort(-sims)
    return order[0], sims

def evaluate(name, pairs, exclude_input, verbose_top=None):
    """pairs: list of (a, b, a_star, expected)"""
    correct, self_ref, n = 0, 0, 0
    skipped = 0
    examples = []
    for a, b, a_star, expected in pairs:
        if not all(w in idx for w in (a, b, a_star, expected)):
            skipped += 1
            continue
        best, sims = analogy(a, b, a_star, exclude_input)
        exp_i = idx[expected]
        n += 1
        # 自指检查: 不排除输入词时, 最优词是否为 3 个输入词之一
        if not exclude_input:
            top_i = int(np.argmax(sims))
            if top_i in (idx[a], idx[b], idx[a_star]):
                self_ref += 1
        if best == exp_i:
            correct += 1
        elif len(examples) < (verbose_top or 0):
            examples.append((f"{a}:{b}::{a_star}:?", idx and next(w for w,i in idx.items() if i==best), expected))
    acc = correct / n if n else 0.0
    return dict(name=name, n=n, skipped=skipped, correct=correct,
                acc=acc, self_ref=self_ref, examples=examples)

# ---------------- 类比测试集 (Mikolov 2013c 风格的精选子集) ----------------

CAPITAL = [  # 百科关系: 国家->首都  (semantic)
    ("greece","athens","china","beijing"), ("japan","tokyo","france","paris"),
    ("russia","moscow","germany","berlin"), ("italy","rome","spain","madrid"),
    ("portugal","lisbon","poland","warsaw"), ("finland","helsinki","sweden","stockholm"),
    ("norway","oslo","denmark","copenhagen"), ("austria","vienna","hungary","budapest"),
    ("ireland","dublin","iceland","reykjavik"), ("canada","ottawa","mexico","mexicocity"),
    ("egypt","cairo","turkey","ankara"), ("india","newdelhi","thailand","bangkok"),
    ("brazil","brasilia","argentina","buenosaires"), ("chile","santiago","peru","lima"),
    ("iraq","baghdad","iran","tehran"), ("vietnam","hanoi","cambodia","phnompenh"),
    ("kenya","nairobi","uganda","kampala"), ("nigeria","abuja","ghana","accra"),
    ("switzerland","bern","belgium","brussels"), ("netherlands","amsterdam","luxembourg","luxembourg"),
]
FAMILY = [  # 词典/语义关系: 家庭角色  (semantic)
    ("man","woman","boy","girl"), ("man","woman","king","queen"),
    ("man","woman","prince","princess"), ("man","woman","uncle","aunt"),
    ("man","woman","father","mother"), ("man","woman","son","daughter"),
    ("man","woman","nephew","niece"), ("man","woman","husband","wife"),
    ("man","king","woman","queen"), ("boy","girl","brother","sister"),
]
PLURAL = [  # 形态学: 名词复数  (syntactic)
    ("apple","apples","banana","bananas"), ("car","cars","bus","buses"),
    ("cat","cats","dog","dogs"), ("child","children","person","people"),
    ("chair","chairs","table","tables"), ("house","houses","building","buildings"),
    ("book","books","pen","pens"), ("song","songs","story","stories"),
    ("city","cities","country","countries"), ("knife","knives","wife","wives"),
    ("mouse","mice","goose","geese"), ("foot","feet","tooth","teeth"),
    ("man","men","woman","women"), ("boy","boys","girl","girls"),
    ("day","days","night","nights"), ("hand","hands","foot","feet"),
    ("problem","problems","question","questions"), ("school","schools","student","students"),
]
PAST_TENSE = [  # 形态学: 动词过去式  (syntactic)
    ("go","went","come","came"), ("eat","ate","drink","drank"),
    ("run","ran","swim","swam"), ("take","took","give","gave"),
    ("write","wrote","speak","spoke"), ("break","broke","steal","stole"),
    ("buy","bought","think","thought"), ("find","found","stand","stood"),
    ("teach","taught","catch","caught"), ("sing","sang","ring","rang"),
    ("drive","drove","ride","rode"), ("fly","flew","grow","grew"),
    ("see","saw","know","knew"), ("begin","began","swim","swam"),
    ("sit","sat","win","won"), ("bring","brought","fight","fought"),
    ("leave","left","feel","felt"), ("sell","sold","tell","told"),
]
COMPARATIVE = [  # 形态学: 比较级/最高级  (syntactic)
    ("big","bigger","small","smaller"), ("good","better","bad","worse"),
    ("tall","taller","short","shorter"), ("fast","faster","slow","slower"),
    ("cold","colder","hot","hotter"), ("large","larger","little","littler"),
    ("high","higher","low","lower"), ("strong","stronger","weak","weaker"),
    ("young","younger","old","older"), ("long","longer","short","shorter"),
]
OPPOSITE = [  # 语义: 形容词反义  (semantic, 词典关系)
    ("good","bad","hot","cold"), ("big","small","fast","slow"),
    ("happy","sad","rich","poor"), ("love","hate","war","peace"),
    ("strong","weak","light","dark"), ("high","low","true","false"),
    ("easy","hard","wet","dry"), ("open","closed","wide","narrow"),
    ("beautiful","ugly","clean","dirty"), ("young","old","new","old"),
    ("loud","quiet","sharp","dull"), ("brave","cowardly","kind","cruel"),
]

SETS = [("capital(百科/国家-首都)", CAPITAL), ("family(语义/家庭角色)", FAMILY),
        ("plural(形态学/复数)", PLURAL), ("past-tense(形态学/过去式)", PAST_TENSE),
        ("comparative(形态学/比较级)", COMPARATIVE), ("opposite(语义/反义词)", OPPOSITE)]

print("\n===== 设置 A: 不排除输入词 (Mikolov 2013c 原始设置) =====")
rows_a = [evaluate(n, p, False) for n, p in SETS]
print("\n===== 设置 B: 排除 3 个输入词 (SLP3 §5.7 要求的修正) =====")
rows_b = [evaluate(n, p, True) for n, p in SETS]

print(f"\n{'类别':<28}{'n':>4}{'A准确率':>10}{'A自指返回':>12}{'B准确率':>10}")
print("-" * 68)
for ra, rb in zip(rows_a, rows_b):
    print(f"{ra['name']:<28}{ra['n']:>4}{ra['acc']*100:>9.1f}%{ra['self_ref']:>11}{rb['acc']*100:>9.1f}%")

tot_a = sum(r['correct'] for r in rows_a) / sum(r['n'] for r in rows_a)
tot_b = sum(r['correct'] for r in rows_b) / sum(r['n'] for r in rows_b)
morph_a = sum(r['acc']*r['n'] for r in rows_a if '形态学' in r['name']) / sum(r['n'] for r in rows_a if '形态学' in r['name'])
sem_a = sum(r['acc']*r['n'] for r in rows_a if '形态学' not in r['name']) / sum(r['n'] for r in rows_a if '形态学' not in r['name'])
morph_b = sum(r['acc']*r['n'] for r in rows_b if '形态学' in r['name']) / sum(r['n'] for r in rows_b if '形态学' not in r['name'])
sem_b = sum(r['acc']*r['n'] for r in rows_b if '形态学' not in r['name']) / sum(r['n'] for r in rows_b if '形态学' not in r['name'])
print("-" * 68)
print(f"{'形态学三类合计':<28}{'':>4}{morph_a*100:>9.1f}%{'':>11}{morph_b*100:>9.1f}%")
print(f"{'语义三类合计':<28}{'':>4}{sem_a*100:>9.1f}%{'':>11}{sem_b*100:>9.1f}%")
print(f"{'全部':<28}{'':>4}{tot_a*100:>9.1f}%{'':>11}{tot_b*100:>9.1f}%")

print("\n===== 逐题失败样例 (设置 B, 每类前 5 个错误) =====")
for n, p in SETS:
    print(f"\n[{n}]")
    shown = 0
    for a, b, a_star, expected in p:
        if not all(w in idx for w in (a, b, a_star, expected)):
            continue
        best, sims = analogy(a, b, a_star, True)
        if best != idx[expected] and shown < 5:
            inv = {i: w for w, i in idx.items()}
            print(f"  {a}:{b}::{a_star}:? -> 模型答 {inv[best]!r} (期望 {expected!r}), "
                  f"余弦(答案,目标)={sims[best]:.3f}, 余弦(期望,目标)={sims[idx[expected]]:.3f}")
            shown += 1
