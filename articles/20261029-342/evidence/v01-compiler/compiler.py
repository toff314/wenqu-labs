from dataclasses import dataclass

# ---------- Lexer ----------
KEYWORDS = {"let", "if", "while", "print", "else"}
TWO_CHAR = {"==", "<=", ">=", "!="}

@dataclass
class Token:
    kind: str
    value: str
    line: int

def lex(src):
    toks, i, line = [], 0, 1
    while i < len(src):
        c = src[i]
        if c in " \t\r":
            i += 1
        elif c == "\n":
            line += 1; i += 1
        elif c == "/" and i + 1 < len(src) and src[i + 1] == "/":
            while i < len(src) and src[i] != "\n":
                i += 1
        elif c.isdigit():
            j = i
            while j < len(src) and src[j].isdigit():
                j += 1
            toks.append(Token("NUMBER", src[i:j], line)); i = j
        elif c.isalpha() or c == "_":
            j = i
            while j < len(src) and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            toks.append(Token(word.upper() if word in KEYWORDS else "IDENT", word, line)); i = j
        elif src[i:i+2] in TWO_CHAR:
            toks.append(Token(src[i:i+2], src[i:i+2], line)); i += 2
        elif c in "+-*/(){};=<>":
            toks.append(Token(c, c, line)); i += 1
        else:
            raise SyntaxError(f"line {line}: unexpected char {c!r}")
    toks.append(Token("EOF", "", line))
    return toks

# ---------- AST ----------
@dataclass
class Num:  value: int
@dataclass
class Var:  name: str
@dataclass
class Bin:  op: str; left: object; right: object
@dataclass
class Let:  name: str; expr: object
@dataclass
class Assign: name: str; expr: object
@dataclass
class Print: expr: object
@dataclass
class If:   cond: object; then: list; other: list
@dataclass
class While: cond: object; body: list

# ---------- Parser (recursive descent) ----------
class Parser:
    def __init__(self, toks):
        self.toks, self.pos = toks, 0
    def peek(self, k=0):
        return self.toks[self.pos + k]
    def eat(self, kind=None):
        tok = self.toks[self.pos]
        if kind and tok.kind != kind:
            raise SyntaxError(f"line {tok.line}: expect {kind}, got {tok.kind} ({tok.value})")
        self.pos += 1
        return tok
    def parse(self):
        out = []
        while self.peek().kind != "EOF":
            out.append(self.statement())
        return out
    def statement(self):
        k = self.peek().kind
        if k == "LET":
            self.eat(); name = self.eat("IDENT").value; self.eat("=")
            e = self.expr(); self.eat(";"); return Let(name, e)
        if k == "PRINT":
            self.eat(); e = self.expr(); self.eat(";"); return Print(e)
        if k == "IF":
            self.eat(); self.eat("("); c = self.expr(); self.eat(")")
            then = self.block(); other = []
            if self.peek().kind == "ELSE":
                self.eat(); other = self.block()
            return If(c, then, other)
        if k == "WHILE":
            self.eat(); self.eat("("); c = self.expr(); self.eat(")")
            return While(c, self.block())
        if k == "{":
            return ("Block", self.block())
        if k == "IDENT" and self.peek(1).kind == "=":
            name = self.eat().value; self.eat("=")
            e = self.expr(); self.eat(";"); return Assign(name, e)
        raise SyntaxError(f"line {self.peek().line}: unexpected {self.peek().kind}")
    def block(self):
        self.eat("{"); out = []
        while self.peek().kind != "}":
            out.append(self.statement())
        self.eat("}"); return out
    def expr(self):    return self.comparison()
    def comparison(self):
        node = self.term()
        while self.peek().kind in ("<", ">", "==", "<=", ">=", "!="):
            op = self.eat().kind; node = Bin(op, node, self.term())
        return node
    def term(self):
        node = self.factor()
        while self.peek().kind in ("+", "-"):
            op = self.eat().kind; node = Bin(op, node, self.factor())
        return node
    def factor(self):
        node = self.unary()
        while self.peek().kind in ("*", "/"):
            op = self.eat().kind; node = Bin(op, node, self.unary())
        return node
    def unary(self):
        if self.peek().kind == "-":
            self.eat(); return Bin("-", Num(0), self.unary())
        return self.primary()
    def primary(self):
        t = self.peek()
        if t.kind == "NUMBER":
            self.eat(); return Num(int(t.value))
        if t.kind == "IDENT":
            self.eat(); return Var(t.value)
        if t.kind == "(":
            self.eat(); e = self.expr(); self.eat(")"); return e
        raise SyntaxError(f"line {t.line}: unexpected {t.kind}")

def ast_str(n, indent=0):
    pad = "  " * indent
    if isinstance(n, Num):  return f"{pad}Num({n.value})"
    if isinstance(n, Var):  return f"{pad}Var({n.name})"
    if isinstance(n, Bin):  return f"{pad}Bin({n.op})\n{ast_str(n.left,indent+1)}\n{ast_str(n.right,indent+1)}"
    if isinstance(n, Let):  return f"{pad}Let({n.name})\n{ast_str(n.expr,indent+1)}"
    if isinstance(n, Assign): return f"{pad}Assign({n.name})\n{ast_str(n.expr,indent+1)}"
    if isinstance(n, Print): return f"{pad}Print\n{ast_str(n.expr,indent+1)}"
    if isinstance(n, If):   return f"{pad}If\n{ast_str(n.cond,indent+1)}\n{pad}Then\n{stmts_str(n.then,indent+1)}\n{pad}Else\n{stmts_str(n.other,indent+1)}"
    if isinstance(n, While): return f"{pad}While\n{ast_str(n.cond,indent+1)}\n{pad}Body\n{stmts_str(n.body,indent+1)}"
    return f"{pad}{n}"

def stmts_str(ss, indent=0):
    return "\n".join(ast_str(s, indent) for s in ss)

# ---------- Bytecode compiler ----------
class Compiler:
    def __init__(self):
        self.code = []
    def emit(self, op, arg=None):
        self.code.append((op, arg)); return len(self.code) - 1
    def compile(self, prog):
        for s in prog: self.stmt(s)
        self.emit("HALT")
        return self.code
    def stmt(self, s):
        if isinstance(s, Let):
            self.expr(s.expr); self.emit("STORE", s.name)
        elif isinstance(s, Assign):
            self.expr(s.expr); self.emit("STORE", s.name)
        elif isinstance(s, Print):
            self.expr(s.expr); self.emit("PRINT")
        elif isinstance(s, If):
            self.expr(s.cond)
            jf = self.emit("JMP_IF_FALSE", None)
            for x in s.then: self.stmt(x)
            if s.other:
                jend = self.emit("JMP", None)
                self.code[jf] = ("JMP_IF_FALSE", len(self.code))
                for x in s.other: self.stmt(x)
                self.code[jend] = ("JMP", len(self.code))
            else:
                self.code[jf] = ("JMP_IF_FALSE", len(self.code))
        elif isinstance(s, While):
            start = len(self.code)
            self.expr(s.cond)
            jf = self.emit("JMP_IF_FALSE", None)
            for x in s.body: self.stmt(x)
            self.emit("JMP", start)
            self.code[jf] = ("JMP_IF_FALSE", len(self.code))
        elif isinstance(s, tuple) and s[0] == "Block":
            for x in s[1]: self.stmt(x)
    def expr(self, e):
        if isinstance(e, Num):  self.emit("CONST", e.value)
        elif isinstance(e, Var): self.emit("LOAD", e.name)
        elif isinstance(e, Bin):
            self.expr(e.left); self.expr(e.right)
            self.emit({"+" : "ADD", "-": "SUB", "*": "MUL", "/": "DIV",
                       "<": "LT", ">": "GT", "==": "EQ", "<=": "LE",
                       ">=": "GE", "!=": "NE"}[e.op])

# ---------- Stack VM ----------
class VM:
    def __init__(self, code):
        self.code, self.stack, self.env, self.pc = code, [], {}, 0
    def run(self):
        out = []
        push, pop = self.stack.append, self.stack.pop
        while True:
            op, arg = self.code[self.pc]; self.pc += 1
            if op == "CONST": push(arg)
            elif op == "LOAD": push(self.env[arg])
            elif op == "STORE": self.env[arg] = pop()
            elif op == "ADD": b, a = pop(), pop(); push(a + b)
            elif op == "SUB": b, a = pop(), pop(); push(a - b)
            elif op == "MUL": b, a = pop(), pop(); push(a * b)
            elif op == "DIV": b, a = pop(), pop(); push(a // b)
            elif op == "LT":  b, a = pop(), pop(); push(1 if a < b else 0)
            elif op == "GT":  b, a = pop(), pop(); push(1 if a > b else 0)
            elif op == "EQ":  b, a = pop(), pop(); push(1 if a == b else 0)
            elif op == "LE":  b, a = pop(), pop(); push(1 if a <= b else 0)
            elif op == "GE":  b, a = pop(), pop(); push(1 if a >= b else 0)
            elif op == "NE":  b, a = pop(), pop(); push(1 if a != b else 0)
            elif op == "JMP": self.pc = arg
            elif op == "JMP_IF_FALSE":
                if pop() == 0: self.pc = arg
            elif op == "PRINT": out.append(pop())
            elif op == "HALT": return out
            else: raise RuntimeError(op)

# ---------- Tree-walk reference ----------
def evaluate(node, env):
    if isinstance(node, Num): return node.value
    if isinstance(node, Var): return env[node.name]
    if isinstance(node, Bin):
        a, b = evaluate(node.left, env), evaluate(node.right, env)
        if node.op == "+": return a + b
        if node.op == "-": return a - b
        if node.op == "*": return a * b
        if node.op == "/": return a // b
        if node.op == "<": return int(a < b)
        if node.op == ">": return int(a > b)
        if node.op == "==": return int(a == b)
        if node.op == "<=": return int(a <= b)
        if node.op == ">=": return int(a >= b)
        if node.op == "!=": return int(a != b)
    raise TypeError(node)

def run_tree(prog, env=None, out=None):
    env = {} if env is None else env
    out = [] if out is None else out
    def exec_stmt(s):
        if isinstance(s, Let): env[s.name] = evaluate(s.expr, env)
        elif isinstance(s, Assign): env[s.name] = evaluate(s.expr, env)
        elif isinstance(s, Print): out.append(evaluate(s.expr, env))
        elif isinstance(s, If):
            (exec_stmts(s.then) if evaluate(s.cond, env) else exec_stmts(s.other))
        elif isinstance(s, While):
            while evaluate(s.cond, env): exec_stmts(s.body)
        elif isinstance(s, tuple) and s[0] == "Block": exec_stmts(s[1])
    def exec_stmts(ss):
        for s in ss: exec_stmt(s)
    exec_stmts(prog)
    return out

if __name__ == "__main__":
    SRC = """
    let base = 2 + 3 * 4;
    print base;
    let i = 0;
    while (i < 3) {
        print i;
        i = i + 1;
    }
    if (base == 14) { print 1; } else { print 0; }
    """
    print("=== TOKENS ===")
    toks = lex(SRC)
    print(" ".join(f"{t.kind}:{t.value}" for t in toks[:24]), "...")
    print("\n=== AST ===")
    prog = Parser(toks).parse()
    print(ast_str(prog[0]))

    print("\n=== BYTECODE (first statement) ===")
    code = Compiler().compile(prog)
    for idx, (op, arg) in enumerate(code[:6]):
        print(f"{idx:02d} {op:<14}{'' if arg is None else arg}")

    print("\n=== VM OUTPUT ===")
    vm_out = VM(code).run()
    tree_out = run_tree(prog)
    print("vm  :", vm_out)
    print("tree:", tree_out)
    assert vm_out == tree_out == [14, 0, 1, 2, 1], (vm_out, tree_out)
    print("Differential check: bytecode VM == tree-walk interpreter  OK")
