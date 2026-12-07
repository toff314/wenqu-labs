import sys
sys.path.insert(0, "../v01-compiler")
from compiler import lex, Parser, Compiler, VM, ast_str

def naive_left_to_right(expr):
    """错误示范：按 token 出现顺序从左到右立即结算。"""
    toks = [t for t in lex(expr + ";") if t.kind not in (";", "EOF")]
    if toks[0].kind == "-":
        acc, i = -int(toks[1].value), 2
    else:
        acc, i = int(toks[0].value), 1
    while i < len(toks):
        op, rhs = toks[i].value, int(toks[i + 1].value)
        if op == "+": acc += rhs
        elif op == "-": acc -= rhs
        elif op == "*": acc *= rhs
        elif op == "/": acc //= rhs
        i += 2
    return acc

def real(expr):
    prog = Parser(lex(f"let x = {expr};")).parse()
    vm = VM(Compiler().compile(prog))
    vm.run()
    return vm.env["x"], prog[0]

cases = ["2 + 3 * 4", "10 - 3 - 2", "2 * 3 + 4 * 5", "-3 * 4 + 2"]
for src in cases:
    naive = naive_left_to_right(src)
    val, _ = real(src)
    print(f"{src:<16} naive={naive:<6} parsed={val:<6} match={naive == val}")

print("\nAST for 2 + 3 * 4:")
_, node = real("2 + 3 * 4")
print(ast_str(node))
