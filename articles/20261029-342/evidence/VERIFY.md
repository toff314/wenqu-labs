# 一手验证记录（第 19 讲：语言魔法）

环境见 `env.txt`：CPython 3.12.12，Linux x86_64，Intel Xeon Platinum 8255C。

## 断言 1：递归下降解析器能正确处理优先级与左结合

- 方法：实现一个"从左到右立即结算"的错误求值器，与递归下降解析 + 字节码执行结果对照。
- 命令：`cd v03-precedence && python3 check.py 2>&1 | tee out.log`
- 输出（`v03-precedence/out.log`）：

```text
2 + 3 * 4        naive=20     parsed=14     match=False
10 - 3 - 2       naive=5      parsed=5      match=True
2 * 3 + 4 * 5    naive=50     parsed=26     match=False
-3 * 4 + 2       naive=-10    parsed=-10    match=True

AST for 2 + 3 * 4:
Let(x)
  Bin(+)
    Num(2)
    Bin(*)
      Num(3)
      Num(4)
```

- 结论：`2 + 3 * 4` 若按书写顺序结算得 20，正确结果 14；`2 * 3 + 4 * 5` 偏差 50 vs 26。优先级不是风格问题，而是语义问题。`10 - 3 - 2` 两者一致（都是 5），证明减法必须左结合——若右结合会得到 9。
- 不成立的条件：该对照只覆盖二元算术与一元负号；对逻辑短路、赋值右结合未验证。

## 断言 2：完整流水线（Lexer → Parser → 字节码 → 栈式 VM）可运行

- 方法：对包含 `let`、`while`、`if/else`、算术与比较的程序，分别用字节码 VM 和树遍历解释器执行，断言输出一致。
- 命令：`cd v01-compiler && python3 compiler.py 2>&1 | tee out.log`
- 输出（`v01-compiler/out.log`）：

```text
=== TOKENS ===
LET:let IDENT:base =:= NUMBER:2 +:+ NUMBER:3 *:* NUMBER:4 ;:; PRINT:print IDENT:base ;:; LET:let IDENT:i =:= NUMBER:0 ;:; WHILE:while (:( IDENT:i <:< NUMBER:3 ):) {:{ ...

=== AST ===
Let(base)
  Bin(+)
    Num(2)
    Bin(*)
      Num(3)
      Num(4)

=== BYTECODE (first statement) ===
00 CONST         2
01 CONST         3
02 CONST         4
03 MUL
04 ADD
05 STORE         base

=== VM OUTPUT ===
vm  : [14, 0, 1, 2, 1]
tree: [14, 0, 1, 2, 1]
Differential check: bytecode VM == tree-walk interpreter  OK
```

- 结论：`2 + 3 * 4` 编译为 `CONST 2; CONST 3; CONST 4; MUL; ADD`，后缀序列天然消解了优先级——先乘后加的顺序被编码进指令顺序，VM 不需要再知道任何优先级规则。
- 不成立的条件：该实现用字典存变量，未做作用域链与闭包；未实现函数调用。

## 断言 3：在 CPython 里，"字节码 VM 更快"并不成立

- 方法：同一段 `while` 循环（20 万次迭代，每次 `s = s + i * 2`）分别交给树遍历解释器与字节码栈式 VM，各跑 5 次取中位数，重复 3 轮。
- 命令：`cd v02-bench && for r in 1 2 3; do python3 bench.py; done 2>&1 | tee out.log`
- 输出（`v02-bench/out.log`）：

```text
tree-walk median:    438.5 ms
bytecode  median:    437.7 ms
speedup         : 1.00x
tree-walk median:    442.2 ms
bytecode  median:    429.7 ms
speedup         : 1.03x
tree-walk median:    436.7 ms
bytecode  median:    437.5 ms
speedup         : 1.00x
```

- 结论：在这个环境下，两种执行方式的耗时落在 1.00x–1.03x，差异在噪声量级。字节码的收益不是"指令更少所以更快"，而是把调度成本从「AST 递归 + isinstance 分派」换成了「取指 + 分派循环」；当宿主语言本身就是解释执行时，两笔开销相当。C 语言实现的 clox 之所以显著快于 jlox，前提是分派用 `switch` 编译成跳转表。
- 不成立的条件：该结论只对 CPython + 本实现成立；换成 C/Rust 写 VM 或加入内联缓存（inline cache）、常量折叠后，比值会变。
- 附：初版 `evaluate` 用字典字面量分派运算符，导致 `a // b` 被提前求值，跑出 `ZeroDivisionError`（完整栈见 `v02-bench/zero-division-traceback.log`）。这是"用字典模拟 switch"的典型陷阱：字典的值会全部求值。修复为 if/elif 链后通过。

## 断言 4：常量折叠单遍不收敛，需迭代到不动点

- 方法：在生成的字节码上做局部窥孔折叠（CONST a; CONST b; OP → CONST result），比较单遍与迭代到不动点的指令数，并断言三种版本的执行结果一致。
- 命令：`cd v04-fold && python3 fold.py 2>&1 | tee out.log`
- 输出（`v04-fold/out.log`）：

```text
let x = 2 + 3 * 4;                         raw= 7  one-pass= 5  fixpoint= 3  same=True
let x = 10 * 10 + 2 * 3;                   raw= 9  one-pass= 5  fixpoint= 3  same=True
let i = 0; let s = 0; while (i < 100) {    raw=20  one-pass=20  fixpoint=20  same=True

2 + 3 * 4 after fixpoint folding:
00 CONST   14
01 STORE   x
02 HALT
```

- 结论：单遍折叠把 7 条压到 5 条，迭代到不动点才压到 3 条；因为折叠产生的新常量需要与更早的常量再次合并，而单遍扫描已经越过那个位置。循环体内的 `i * 2` 不折叠，因为 `i` 不是编译期常量。三种版本输出一致，说明变换保持了语义。
- 不成立的条件：该折叠只处理算术，不处理比较与短路；未做常量传播，故变量参与的子表达式一律不折叠。
