#!/usr/bin/env python3
"""lab-03：SQLite FTS5 三索引的中文检索行为实测。

验证目标（源自 hermes_state_fts.py:34-40 的源码注释）：
"The trigram tokenizer needs >=3 chars per query term, so 1-2 char CJK terms
(ubiquitous in Korean/Chinese: 일본, 구글, 项目, ...) fall through to a LIKE
full-table scan — measured 3-6s CPU per query on multi-GB installs"

实测：unicode61 与 trigram 两种 tokenizer 对中文查询词的行为差异，
以及 LIKE 全表扫描 vs MATCH 索引查询的耗时差距（合成语料放大演示）。
"""
import sqlite3
import sys
import time

print(f"[env] python {sys.version.split()[0]}  sqlite={sqlite3.sqlite_version}")
# SQLite 的 FTS5 是否可用
try:
    con = sqlite3.connect(":memory:")
    con.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
    print("[env] FTS5: available")
except sqlite3.OperationalError as e:
    print(f"[env] FTS5: UNAVAILABLE ({e})")
    sys.exit(1)

con = sqlite3.connect(":memory:")
cur = con.cursor()
cur.execute("CREATE VIRTUAL TABLE msgs_uni USING fts5(content, tokenize='unicode61')")
cur.execute("CREATE VIRTUAL TABLE msgs_tri USING fts5(content, tokenize='trigram')")

# 合成语料：4000 条中文会话消息（含目标词"项目"与干扰文本），每条 ~200 字
sentences = [
    "这个项目的核心问题是上下文压缩阈值设置得太保守导致频繁触发",
    "帮我查一下上周项目会议的纪要和行动项完成情况",
    "日本語のテスト 문장 구글 검색 프로젝트 일본 테스트",
    "项目的部署脚本在 cron 里配置好了每天凌晨执行",
    "用户画像文件 USER.md 的字符上限是 1375 需要精简",
]
corpus = []
for i in range(4000):
    base = sentences[i % len(sentences)]
    corpus.append(f"第{i}条会话消息 {base} 补充说明编号{i} 一些无关的填充文字让文档变得足够长" * 2)
cur.executemany("INSERT INTO msgs_uni(content) VALUES (?)", [(c,) for c in corpus])
cur.executemany("INSERT INTO msgs_tri(content) VALUES (?)", [(c,) for c in corpus])
con.commit()
print(f"[data] 合成语料: {len(corpus)} 条中文消息, 总字符 {sum(len(c) for c in corpus):,}")

def timed(label, sql, params=()):
    t0 = time.perf_counter()
    try:
        rows = cur.execute(sql, params).fetchall()
        status = f"命中 {len(rows)} 行"
    except sqlite3.OperationalError as e:
        rows = None
        status = f"ERROR: {e}"
    dt = (time.perf_counter() - t0) * 1000
    print(f"  {label:34s} {status:28s} {dt:8.2f} ms")
    return rows, dt

print("[test1] 两字中文词「项目」的 tokenizer 行为差异")
timed("unicode61 MATCH '项目'", "SELECT rowid FROM msgs_uni WHERE msgs_uni MATCH ?", ("项目",))
timed("trigram   MATCH '项目'", "SELECT rowid FROM msgs_tri WHERE msgs_tri MATCH ?", ("项目",))
r_like, _ = timed("LIKE 全表扫描 '%项目%'", "SELECT rowid FROM msgs_uni WHERE content LIKE ?", ("%项目%",))

print("[test2] 四字以上中文短语「项目会议」")
timed("unicode61 MATCH '\"项目会议\"'", "SELECT rowid FROM msgs_uni WHERE msgs_uni MATCH ?", ('"项目会议"',))
timed("trigram   MATCH '\"项目会议\"'", "SELECT rowid FROM msgs_tri WHERE msgs_tri MATCH ?", ('"项目会议"',))

print("[test3] 索引查询 vs 全表扫描的性能比（放大语料同比例外推）")
r_match, t_match = timed("trigram MATCH '\"项目会议\"'(索引)", "SELECT rowid FROM msgs_tri WHERE msgs_tri MATCH ?", ('"项目会议"',))
r_like, t_like = timed("LIKE '%项目会议%'(全表扫描)", "SELECT rowid FROM msgs_uni WHERE content LIKE ?", ("%项目会议%",))
if r_match is not None and r_like is not None and set(x[0] for x in r_match) == set(x[0] for x in r_like):
    print(f"[verify] 两种查询结果集一致: PASS  (索引 {t_match:.2f}ms vs 全表扫描 {t_like:.2f}ms, 差 {t_like/max(t_match,0.01):.1f}x)")
else:
    print("[verify] 结果集不一致或查询失败: CHECK MANUALLY")
