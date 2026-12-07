import sys
sys.path.insert(0, "../v01-compiler")
from compiler import lex, Parser, Compiler, VM

ARITH = {"ADD": lambda a, b: a + b, "SUB": lambda a, b: a - b,
         "MUL": lambda a, b: a * b, "DIV": lambda a, b: a // b}

def fold_once(code):
    out, i = [], 0
    while i < len(code):
        if (i + 2 < len(code) and code[i][0] == "CONST"
                and code[i + 1][0] == "CONST" and code[i + 2][0] in ARITH):
            a, b, op = code[i][1], code[i + 1][1], code[i + 2][0]
            out.append(("CONST", ARITH[op](a, b)))
            i += 3
        else:
            out.append(code[i]); i += 1
    return out

def fold_fixpoint(code):
    while True:
        nxt = fold_once(code)
        if nxt == code:
            return code
        code = nxt

progs = [
    "let x = 2 + 3 * 4;",
    "let x = 10 * 10 + 2 * 3;",
    "let i = 0; let s = 0; while (i < 100) { s = s + i * 2; i = i + 1; }",
]
for src in progs:
    prog = Parser(lex(src)).parse()
    raw = Compiler().compile(prog)
    once = fold_once(raw)
    fix = fold_fixpoint(raw)
    outs = [VM(c).run() for c in (raw, once, fix)]
    assert outs[0] == outs[1] == outs[2], outs
    print(f"{src[:40]:<42} raw={len(raw):>2}  one-pass={len(once):>2}  fixpoint={len(fix):>2}  same={outs[0]==outs[2]}")

print("\n2 + 3 * 4 after fixpoint folding:")
for pc, (op, arg) in enumerate(fold_fixpoint(Compiler().compile(Parser(lex("let x = 2 + 3 * 4;")).parse()))):
    print(f"{pc:02d} {op:<8}{'' if arg is None else arg}")
