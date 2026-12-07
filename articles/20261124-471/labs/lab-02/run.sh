#!/bin/bash
# lab-02: fixture 作用域对 setup 次数与总耗时的影响（真实 pytest 运行）
# 问题：10 个测试用 function 级"重资源"fixture 与 module 级，setup 次数差多少、耗时差多少？
set -u
mkdir -p /tmp/lab02_work && cd /tmp/lab02_work
export PYTHONDONTWRITEBYTECODE=1

cat > conftest.py <<'PY'
import time, json, pathlib

COUNT_FILE = pathlib.Path("/tmp/lab02_work/setup_counts.json")

def heavy_setup():
    """模拟重资源初始化：固定耗时 ~50ms"""
    time.sleep(0.05)
    return {"conn_id": id(object())}

import pytest

def _record(kind):
    counts = json.loads(COUNT_FILE.read_text()) if COUNT_FILE.exists() else {"function": 0, "module": 0}
    counts[kind] += 1
    COUNT_FILE.write_text(json.dumps(counts))

@pytest.fixture
def heavy_function():
    _record("function")
    return heavy_setup()

@pytest.fixture(scope="module")
def heavy_module():
    _record("module")
    return heavy_setup()
PY

cat > test_scopes.py <<'PY'
import pytest

@pytest.mark.parametrize("i", range(10))
def test_function_scoped(heavy_function, i):
    assert heavy_function["conn_id"]

@pytest.mark.parametrize("i", range(10))
def test_module_scoped(heavy_module, i):
    assert heavy_module["conn_id"]
PY

rm -f /tmp/lab02_work/setup_counts.json
echo "===== 20 个测试（10 用 function 级 + 10 用 module 级）真实运行 ====="
python3 -m pytest test_scopes.py --durations=2 2>&1 | tail -8

echo
echo "===== setup 执行次数统计（来自 conftest 计数文件）====="
python3 -c "
import json
c = json.load(open('/tmp/lab02_work/setup_counts.json'))
print(f'function 级 fixture: 10 个测试 -> setup 执行 {c[\"function\"]} 次')
print(f'module   级 fixture: 10 个测试 -> setup 执行 {c[\"module\"]} 次')
print(f'结论: 每次重资源 setup 0.05s，function 级纯 setup 开销 {c[\"function\"]*0.05:.2f}s，module 级仅 {c[\"module\"]*0.05:.2f}s，差距 {c[\"function\"]//max(c[\"module\"],1)} 倍')
"
