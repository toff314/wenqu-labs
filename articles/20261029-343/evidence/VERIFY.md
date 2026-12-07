# 证据清单（第 20 讲 · 命令之源）

所有数据均在 `opencloudos 9 / kernel 6.6.92 / Python 3.12.12` 上实跑，代码见同目录。

## 1. 管道正确性
`python3 myshell.py -c "echo 'banana apple cherry' | tr ' ' '\n' | sort"`
输出：`apple / banana / cherry`，rc=0。

## 2. 多级管道
`seq 1 10 | grep 5 | wc -l` → `1`。

## 3. 重定向
`cat < in > out` 得到三行；`echo appended >> out` 追加成功。

## 4. 命令不存在
`no_such_cmd_xyz` → stderr 提示，退出码 **127**（execvp 失败约定）。

## 5. fork+exec 延迟（bench.py）
- fork + execvp(`/bin/true`)：**约 1.1 ms / 次**（300 次平均，动态链接程序加载占大头）
- 纯用户态自增：**约 52 ns / 次**
- 由此可算出：一次进程创建约等于 2 万条简单指令的量级（1.1ms / 52ns ≈ 2.1 万）

## 6. 管道吞吐（bench.py）
32 MB 经 `pipe()` 单向传输：**约 1.3 GB/s**（0.023–0.025 s）。

## 7. SIGINT 语义（bench.py）
父进程忽略 SIGINT，子进程恢复默认；向子进程发 SIGINT 后，子进程被信号 2 终止，父进程存活。

## 8. 交互式验证（pty_test.py）
- `cd /tmp` 后 `pwd` → `/tmp`：证明 cd 必须在 shell 自身进程内执行（内置命令）。
- 前台 `sleep 30` 按 Ctrl+C → 回到提示符，随后 `echo alive` 正常输出：证明 SIGINT 只杀前台子进程，shell 存活。
- `exit` → shell 退出。

## 9. 系统调用序列（strace_pipe.log）
一条 `echo hi | cat > file` 只涉及：
`pipe2([r,w])` → `clone()`（两次，即 fork）→ 子进程 `dup2(w,1)` / `dup2(r,0)` / `dup2(file,1)` → `execve()` → 父进程 `wait4()`。
execvp 的 PATH 搜索表现为对每个目录依次尝试 `execve`，直到 `/bin/echo` 成功。

## 复现
```
python3 run_evidence.py | tee run_evidence.out
python3 bench.py | tee bench.out
python3 pty_test.py | tee pty_test.out
strace -f -qq -e trace=pipe2,clone,execve,dup2,wait4 -o strace_pipe.log \
  python3 myshell.py -c "echo hi | cat > /tmp/ev_strace.txt"
```
