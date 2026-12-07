#!/bin/bash
# lab-03: 反直觉发现与隐藏功能验证
# A. pytest.skip 派生自 BaseException —— except Exception 拦不住它（反直觉）
# B. pytest.approx 能直接比较 list / dict（隐藏功能）
# C. pytest.fail 同样是 BaseException
set -u
mkdir -p /tmp/lab03_work && cd /tmp/lab03_work
export PYTHONDONTWRITEBYTECODE=1

echo "===== A. OutcomeException 继承链检查 ====="
python3 - <<'PY'
import pytest
print("pytest.skip 的异常类型:", pytest.skip.__class__.__name__ if callable(pytest.skip) else type(pytest.skip))
PY
cat > check_inheritance.py <<'PY'
from _pytest.outcomes import OutcomeException, Skipped, Failed, XFailed
for cls in (OutcomeException, Skipped, Failed, XFailed):
    print(f"{cls.__name__:18s} MRO: {' -> '.join(c.__name__ for c in cls.__mro__)}")
PY
python3 check_inheritance.py

echo
echo "===== B. 实战验证：try/except Exception 拦不住 pytest.skip ====="
cat > test_skip_not_swallowed.py <<'PY'
import pytest

def test_skip_cannot_be_caught():
    try:
        pytest.skip("平台不支持此特性")
    except Exception:
        print("被 except Exception 捕获了！测试本应继续往下走")
        assert False, "如果走到这里说明 skip 被吞掉了"
    # 如果 skip 生效，这两行永远不会执行
    print("skip 之后的代码")
PY
python3 -m pytest test_skip_not_swallowed.py -v -rs 2>&1

echo
echo "===== C. 反面教材：用 except BaseException 才能拦住（错误示范）====="
cat > test_baseexception_trap.py <<'PY'
import pytest

def test_wrong_way_to_catch():
    try:
        pytest.skip("demo")
    except BaseException:
        # 这会连 KeyboardInterrupt / SystemExit 一起吞掉 —— 绝对反模式
        raise AssertionError("skip 被吞了：这正是把 OutcomeException 当 Exception 的代价")
PY
python3 -m pytest test_baseexception_trap.py 2>&1 | rg -A2 "AssertionError|passed|failed" | head -6

echo
echo "===== D. 隐藏功能：pytest.approx 直接比较 list 和 dict ====="
cat > test_approx_containers.py <<'PY'
from pytest import approx

def test_approx_list():
    assert [0.1 + 0.2, 0.3] == approx([0.3, 0.3])   # 列表也可以

def test_approx_dict():
    assert {"pi": 3.14159265, "e": 2.71828} == approx({"pi": 3.14159, "e": 2.71828})

def test_approx_scalar():
    assert 0.1 + 0.2 == approx(0.3)
PY
python3 -m pytest test_approx_containers.py -v 2>&1 | rg "PASSED|FAILED|passed"

echo
echo "===== E. 隐藏功能：--lf 只重跑上次失败的用例 ====="
cat > test_cache_demo.py <<'PY'
import pytest

@pytest.mark.parametrize("v", [1, 2, 3, 4, 5])
def test_even(v):
    assert v % 2 == 0, f"{v} 不是偶数"
PY
echo "--- 第一次运行（3 个奇数失败）---"
python3 -m pytest test_cache_demo.py 2>&1 | tail -2
echo "--- 第二次运行：加 --lf，只重跑失败的 3 个 ---"
python3 -m pytest test_cache_demo.py --lf -v 2>&1 | rg "::|passed|failed" | head -8
