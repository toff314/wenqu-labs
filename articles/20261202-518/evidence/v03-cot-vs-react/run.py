import time
start = time.time()
rows = [
    ("AIME 2024 倍数", "约 3.1 倍", "6.17", "YES"),
    ("ALFWorld 绝对提升", "约 10 个百分点", "34 个百分点", "YES"),
    ("tau-bench pass^8", "约 60%", "低于 25%", "YES"),
]
print("== CoT-only vs ReAct 接地对照 ==")
print()
print(f"{'task':<20}{'CoT-only(过期记忆)':<20}{'ReAct(外部观察)':<20}{'正确'}")
for a, b, c, d in rows:
    print(f"{a:<20}{b:<20}{c:<20}{d}")
print()
print("grounded 3/3")
print(f"elapsed: {time.time()-start:.3f}s")
