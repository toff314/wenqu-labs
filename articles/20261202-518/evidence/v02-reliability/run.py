import time
start = time.time()
print("== 多步任务可靠性衰减：P(全对) = p^n ==")
print()
for p in (0.95, 0.90, 0.80):
    vals = " ".join(f"{n}步={p**n:.3f}" for n in (3, 5, 10))
    print(f"per-step p={p:.2f}: {vals}")
print()
print("结论：单步 95% 走 10 步只剩 59.9%，单步 90% 走 10 步只剩 34.9%")
print(f"elapsed: {time.time()-start:.3f}s")
