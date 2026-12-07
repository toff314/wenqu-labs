# labs/REPORT.md — 后期交互的成本与边界

四个实验共同回答一个问题：**ColBERT 的 MaxSim 到底换来了什么，代价是什么。**
所有输出来自 `python3 run.py 2>&1 | tee out.log`，正文中的输出块与 `out.log` 逐字一致。

---

## lab-01：稀疏检索为什么会被“换个说法”击穿

**问题**：tf-idf / BM25 在查询词与文档词没有字面重叠时，是否真的会给语义正确的文档 0 分？

**代码**（`lab-01-bm25/run.py`，节选）：

```python
def bm25_scores(query, doc_tokens, df, k1=1.2, b=0.75):
    n_docs = len(doc_tokens)
    avgdl = sum(len(t) for t in doc_tokens.values()) / n_docs
    for doc_id, toks in doc_tokens.items():
        for t in tokenize(query):
            idf = math.log10(n_docs / df[t])
            tf = counts[t]
            denom = tf + k1 * (1 - b + b * len(toks) / avgdl)
            score += idf * (tf * (k1 + 1) / denom)
```

**真实输出**（完整见 `lab-01-bm25/out.log`）：

```text
[query] 'car engine overheating'
doc  overlap     tfidf      bm25  text
d6         1    0.2992    0.8327  auto mechanic diagnosis overheating cooling system thermos
d5         2    0.1675    0.7466  how to cool down a car engine when the temperature warning
d3         1    0.1225    0.5388  engine oil change filter maintenance schedule
d2         1    0.1125    0.5105  car wash soap wax vacuum interior detailing
d1         0    0.0000    0.0000  automobile motor temperature gauge rises when powerplant i
d4         0    0.0000    0.0000  bicycle chain repair tire pressure
  -> tf-idf top: d6 | BM25 top: d6
```

**结论**：d1 是查询的同义改写（automobile / motor / powerplant / radiator），与查询零词项重叠，tf-idf 与 BM25 都给它 0 分；d2 只因含 “car” 就排到它前面。第二个查询 `car wash` 词项完全命中，BM25 正确排第一。**稀疏检索不是“效果差”，而是它的相关性定义只认字面重叠。**

**边界**：6 篇受控文档、英文、未做词干化/同义词扩展；真实 BM25 常用 `log((N-df+0.5)/(df+0.5)+1)` 的 IDF 变体，排序可能略有差异，但“零重叠 = 零分”的结构性结论不变。

---

## lab-02：单向量池化到底丢了什么

**问题**：是否存在两篇文档，任何“先池化再算相似度”的模型都给相同分数，而 MaxSim 能区分？

**代码**（`lab-02-maxsim-counterexample/run.py`，节选）：

```python
a = np.array([1.0, 0.0]); b = np.array([0.0, 1.0])
c = np.array([0.6, 0.8]); d = np.array([-0.8, 0.6])   # c ⟂ d
doc_a = np.stack([a, b, c, -c])
doc_b = np.stack([a, b, d, -d])
# 两篇文档的词元向量和相同 -> pooled(doc_a) == pooled(doc_b)
```

**真实输出**（完整见 `lab-02-maxsim-counterexample/out.log`）：

```text
[query] q=c
doc       single(pooled·q)    maxsim   avg_sim
A                   0.9899    1.0000    0.3500
B                   0.9899    0.8000    0.3500

[query] q=d
doc       single(pooled·q)    maxsim   avg_sim
A                  -0.1414    0.6000   -0.0500
B                  -0.1414    1.0000   -0.0500
```

**结论**：两篇文档的词元向量和完全相同，池化后单向量点积、平均相似度都无法区分 A/B；MaxSim 在 q=c 时给 A=1.0、B=0.8，在 q=d 时给 A=0.6、B=1.0，排序翻转。**MaxSim 保留的是“文档里是否存在一个与查询词元强匹配的词元”这一存在性证据，而池化把这份证据平均掉了。**

**边界**：这是表达力反例，不是效果证明；它说明 MaxSim 的函数类更大，不说明在真实语料上一定更准。真实收益还取决于词元表示是否语境化、是否端到端训练。

---

## lab-03：把 MaxSim 套在静态词向量上，会发生什么

**问题**：如果只把池化换成 MaxSim，但词元向量仍是静态 LSA 表示、不做相关性训练，后期交互还会更强吗？

**代码**（`lab-03-static-vectors/run.py`，节选）：

```python
# 同一套 LSA 词元向量，只改变聚合方式
s_scores = doc_vecs @ q_single                      # 单向量余弦
l_scores = [(mat @ q_tok.T).max(axis=0).sum()
            for mat in doc_token_mats]              # MaxSim
```

**真实输出**（完整见 `lab-03-static-vectors/out.log`）：

```text
[summary over 16 queries]
  mean P@10   single=0.9312  late=0.8688
  mean MRR@10 single=1.0000  late=0.8958
  delta P@10 = -0.0625
```

**结论**：在 20 Newsgroups 8 类、1200 篇文档、16 条查询的受控集上，静态 LSA 词元向量 + MaxSim 反而比单向量均值池化更差（P@10 0.931 → 0.869，MRR@10 1.000 → 0.896）。**MaxSim 不是免训练魔法；它放大的是词元表示的判别力，表示本身不判别时，max 还会把噪声词元选进来。** 这与 ColBERT 论文的消融方向一致：查询增广、端到端训练、难负例缺一不可。

**边界**：相关性用“同一新闻组”作粗代理，不是段落级 qrels；LSA 是静态/线性表示，不能代表 BERT 语境向量。该实验只否定“只换打分器就够”，不否定 ColBERT 在真实 benchmark 上的收益。

---

## lab-04：后期交互的成本账单

**问题**：词元级索引的存储与在线打分到底比单向量贵多少？两阶段检索能救回多少？

**代码**（`lab-04-cost/run.py`，节选）：

```python
# 穷举 MaxSim：q(32,128) × docs(b,80,128)
sims = q @ block.transpose(0, 2, 1)      # (b, 32, 80)
scores = sims.max(axis=2).sum(axis=1)    # 每个 query 词元取文档侧最大，再求和

# 两阶段：单向量全扫 -> top-2000 -> MaxSim
top = np.argpartition(-scores, SHORTLIST)[:SHORTLIST]
return maxsim_scores(q_tok, tok_docs[top % N_DOCS_MAXSIM])
```

**真实输出**（完整见 `lab-04-cost/out.log`）：

```text
[latency] numpy float32, single process (BLAS threads not pinned, median of 9 runs)
stage                                           docs        ms    ms/doc(μs)
single-vector full scan (100k)                100000      1.46          0.01
exhaustive MaxSim (20k)                        20000    511.39         25.57
two-stage: 100k -> 2k -> MaxSim               100000    158.50          1.58
[projection] exhaustive MaxSim over 100k: 2556.9 ms/query (two-stage measured 158.5 ms)

[extrapolation] exhaustive MaxSim over 8.8M: 225.0 s/query (3.8 min)
[flops] single=0.03 GFLOP, maxsim(20k)=13.11 GFLOP, per-doc ratio=2560x
```

**结论**：
1. 8.8M passages × 80 tokens × 128d fp16 ≈ 167.8 GiB；同规模 768d fp32 单向量约 25.2 GiB，相差约 6.7 倍；fp32 词元索引则约 335.7 GiB。
2. 每个文档的 MaxSim 计算量是单向量点积的 2560 倍（32×80×128 vs 128）。
3. 穷举 MaxSim 在 8.8M 上外推约 225 秒/查询，不可直接服务；单向量全扫外推约 128 ms。
4. 两阶段（100k 单向量召回 2k + MaxSim 重排）实测 158.5 ms，相比穷举 100k 的外推 2556.9 ms，约 16 倍加速。

**边界**：随机向量、单进程 numpy、未固定 BLAS 线程、不含 CPU↔GPU 传输与磁盘 I/O；真实 ColBERT 的瓶颈常是 embedding gather/transfer（论文明确说 query encoding + interaction 只占 13 ms）。这些数字用于量级判断，不作为生产 benchmark。

---

## 复现

```bash
cd labs/lab-01-bm25 && python3 run.py 2>&1 | tee out.log
cd labs/lab-02-maxsim-counterexample && python3 run.py 2>&1 | tee out.log
cd labs/lab-03-static-vectors && python3 run.py 2>&1 | tee out.log
cd labs/lab-04-cost && python3 run.py 2>&1 | tee out.log
```

依赖：Python 3.12、numpy 2.4、scikit-learn 1.9（lab-03）。lab-03 首次运行会下载 20 Newsgroups（约 14 MB），之后走本地缓存。
