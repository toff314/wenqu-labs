# Labs REPORT：pytest使用指南

环境：Python 3.12.12+ / pytest 9.0.3 / pluggy 1.6.0 / Linux 6.6.92 x86_64 / 4 核（见 env.txt）
源码引用基线：pytest-dev/pytest main 分支（9.0.0 之后 973 commits，浅克隆于 labs/pytest-src）

## lab-01：assert 重写的收益与原理

- **问题**：unittest 的 assertEqual 与 pytest 裸 assert 失败时信息量差多少？重写后的代码到底变成了什么？
- **代码**：lab-01/run.sh（含 test_unittest_style.py / test_pytest_style.py / test_expr.py + AST 解析脚本）
- **真实输出**：lab-01/out.log（完整贴入正文第四章）
- **结论**：
  1. 裸 assert `alice == bob` 失败时 pytest 逐项列出 4 个 differing items，无需任何辅助方法；
  2. 复合表达式 `assert env == "prod" and ready == replicas` 失败时直接点出 `ready == replicas` 为 False 的中间值；
  3. AST 层验证：`assert 1 + 1 == 3` 被重写为 @py_assert0..@py_assert6 中间变量 + `_call_reprcompare` + `raise AssertionError`——assert 语句在导入时被整段替换。
- **边界**：输出格式随 pytest 版本可能微调；`-O` 模式下 assert 被剥离，重写机制整体失效。

## lab-02：fixture 作用域量化

- **问题**：10 个测试使用重资源 fixture（单次 setup 50ms），function 级与 module 级的 setup 次数/开销差多少？
- **代码**：lab-02/run.sh（conftest 计数 + test_scopes.py 参数化 20 个用例）
- **真实输出**：lab-02/out.log
- **结论**：function 级 setup 10 次（0.50s 纯 setup 开销），module 级 setup 1 次（0.05s），**10 倍差距**；--durations 确认 setup 阶段出现在每条 function 级用例上。
- **边界**：结论仅对"重资源 setup + 测试本身极轻"的场景成立；轻量 fixture 无需调 scope。

## lab-03：反直觉设计与隐藏功能

- **问题**：① pytest.skip 为什么除不掉（except Exception）？② approx 是否支持容器？③ --lf 是否只跑失败用例？
- **代码**：lab-03/run.sh
- **真实输出**：lab-03/out.log
- **结论**：
  1. `Skipped -> OutcomeException -> BaseException`（MRO 实测），pytest.skip 穿透 `except Exception`，被标为 SKIPPED 而非继续执行；用 `except BaseException` 反而吞掉 skip 并导致断言失败（反面教材实测）；
  2. approx 直接比较 list / dict / 标量三态全部 PASSED；
  3. --lf 第二次运行 `3 failed, 2 deselected`，只重跑失败用例，缓存来自 .pytest_cache。
- **边界**：OutcomeException 属内部 API，名可变（9.0.3 实测 skip 类型名 `_Skip`）；--lf 依赖 .pytest_cache 目录未被清理。

## T4 重跑记录

- 2026-11-24 重跑 lab-02/run.sh、lab-03/run.sh（exit=0），输出与 out.log 一致。
