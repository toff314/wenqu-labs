import sys, time, statistics
sys.path.insert(0, "../v01-compiler")
from compiler import lex, Parser, Compiler, VM, run_tree

N = 200_000
SRC = f"""
let i = 0;
let s = 0;
while (i < {N}) {{
    s = s + i * 2;
    i = i + 1;
}}
print s;
"""

prog = Parser(lex(SRC)).parse()
code = Compiler().compile(prog)

def bench(fn, repeat=5):
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        res = fn()
        times.append((time.perf_counter() - t) * 1000)
    return statistics.median(times), res

vm_ms, vm_out = bench(lambda: VM(code).run())
tree_ms, tree_out = bench(lambda: run_tree(prog))

assert vm_out == tree_out, (vm_out, tree_out)
print(f"iterations      : {N}")
print(f"bytecode insns  : {len(code)}")
print(f"VM stack        : {vm_out[0]} (expected {(N-1)*N})")
print(f"tree-walk median: {tree_ms:8.1f} ms")
print(f"bytecode  median: {vm_ms:8.1f} ms")
print(f"speedup         : {tree_ms / vm_ms:.2f}x")
