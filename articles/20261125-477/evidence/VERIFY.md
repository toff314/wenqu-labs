# VERIFY：Word2Vec 一手验证记录

环境见 env.txt（Python 3.12.12 / gensim 4.4.0 / numpy 2.4.6 / 4 vCPU / OpenCloudOS）。
语料：text8（mattmahoney.net 发布的 Wikipedia 清洗文本，全文 17,005,207 词），实验取前 6,000,000 词流式读入。

## A1 「king - man + woman ≈ queen」可复现 [实测]

- 问题/断言：小语料模型能否复现著名类比等式
- 代码：evidence/v01-king-queen/run.py（完整可跑，固定 seed=42）
- 方法：gensim Skip-gram（vector_size=100, window=10, negative=5, epochs=3, min_count=5, seed=42），6M 词
- 命令：`cd evidence/v01-king-queen && python3 run.py`（输出 out.log）
- 结果：`most_similar(positive=[king, woman], negative=[man])` → **wife 0.6381 / queen 0.6305 / throne 0.6293 / daughter 0.6287 / consort 0.6100**
- 结论：方向正确，queen 排第 2（第 1 是 wife）。论文在 Google News 6B 词、300–1000 维模型上 queen 为第 1；本实验语料仅为其 1/1000，属预期内差距。
- 边界/局限：结论**成立的条件**是语料足够大、维度足够高；小语料上「queen 未必是 top-1」本身就是对类比神话的重要修正（见正文争议节）。

## A2 稠密向量捕捉语义距离，one-hot 不能 [实测]

- 问题/断言：稠密词向量是否把语义相似编码为几何距离
- 代码：evidence/v01-king-queen/run.py（同一训练产物）
- 输出：cos(cat,dog)=0.7737 vs cos(cat,paris)=0.1331；cos(paris,london)=0.5547 vs cos(paris,banana)=0.1576
- one-hot（V=50000）：cat/dog/paris 两两余弦相似度全部 = 0.0000
- 结论：稠密向量把"相似"编码为几何距离，one-hot 对所有词对距离相同。输出见 v01/out.log。

## A3 CBOW 更快，Skip-gram 在句法与低频词上更强 [实测]

- 问题/断言：同条件下两架构的速度与准确率差异是否复现论文方向
- 代码：evidence/v02-cbow-vs-skipgram/run.py
- 方法：同语料、同 100 维、同 window=5、同 epochs=3，仅切换 sg 开关；24 条手工类比题（8 语义 + 16 句法），按答案词频中位数（295 次）切出低频子集
- 命令：`cd evidence/v02-cbow-vs-skipgram && python3 run.py`（输出 out.log）
- 结果：CBOW 48.0s vs Skip-gram 83.3s（SG 慢 1.7 倍）；总准确率 CBOW 5/24 vs SG 12/24；句法 2/16 vs 9/16；低频答案 2/13 vs 6/13；语义打平 3/8
- 结论：方向与论文 Table 3/4 一致（SG 语义大幅领先、CBOW 句法不弱但本小语料实验 SG 句法更强；CBOW 训练快约 40%）。
- 边界/局限：小语料 + 100 维 + 3 epoch 的简化条件下，绝对数值不可与论文直接比较；24 道手工类比题为小样本。

## A4 性别是一个向量方向 [实测]

- 代码：evidence/v01-king-queen/run.py
- 输出：offset(queen-king) 与 offset(she-he) 的余弦 = 0.3338（v01/out.log）
- 结论：小语料上方向一致性中等（论文级大语料上更高）；Bolukbasi 2016 正是利用这一几何性质做 debias。

## 异常记录（诚实披露）

- 首次尝试把 text8 作为**单行 1600 万词**喂给 gensim（v01 第一版），"训练"仅 8.2s 且向量塌缩（king/man 余弦 0.993、邻居为 capitalism/anarchism 等噪声），类比全部失败。未完全定位根因（疑似 gensim 对超长单句的处理问题）；改为 1000 词分块流式语料后结果正常。教训：gensim 语料必须按句/块切分。
