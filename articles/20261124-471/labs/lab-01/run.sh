#!/bin/bash
# lab-01: 验证 pytest assert 重写机制的真实收益
# 问题：unittest 的 self.assertEqual 与 pytest 裸 assert 失败时，哪个给出更多信息？
set -u
export PYTHONDONTWRITEBYTECODE=1
mkdir -p /tmp/lab01_work && cd /tmp/lab01_work

cat > test_unittest_style.py <<'PY'
import unittest

class TestUser(unittest.TestCase):
    def test_user_compare(self):
        alice = {"name": "Alice", "age": 30, "tags": ["admin", "dev"], "addr": {"city": "Beijing"}}
        bob   = {"name": "Bob",   "age": 31, "tags": ["dev", "ops"],  "addr": {"city": "Shanghai"}}
        self.assertEqual(alice, bob)
PY

cat > test_pytest_style.py <<'PY'
# pytest 风格：直接写裸 assert，无任何辅助方法
def test_user_compare():
    alice = {"name": "Alice", "age": 30, "tags": ["admin", "dev"], "addr": {"city": "Beijing"}}
    bob   = {"name": "Bob",   "age": 31, "tags": ["dev", "ops"],  "addr": {"city": "Shanghai"}}
    assert alice == bob
PY

echo "===== A. unittest 风格失败输出 ====="
python3 -m pytest test_unittest_style.py -q 2>&1 | tee /dev/stderr | true
python3 -m pytest test_unittest_style.py 2>&1
echo
echo "===== B. pytest 裸 assert 失败输出 ====="
python3 -m pytest test_pytest_style.py 2>&1

echo
echo "===== C. 复合表达式失败：pytest 子表达式内省 ====="
cat > test_expr.py <<'PY'
def test_deploy_ready():
    env = "prod"
    replicas = 3
    ready = 2
    # 复合断言：unittest 里根本没有对应方法，只能拆成多条
    assert env == "prod" and ready == replicas, "deployment not ready"
PY
python3 -m pytest test_expr.py 2>&1

echo
echo "===== D. 反直觉：assert 重写后的字节码长什么样 ====="
python3 - <<'PY'
import ast, sys
from _pytest.assertion.rewrite import rewrite_asserts
src = "def test_x():\n    assert 1 + 1 == 3\n"
tree = ast.parse(src)
rewrite_asserts(tree, src.encode())
print("--- 重写后的 AST（关键部分）---")
print(ast.unparse(tree))
PY
