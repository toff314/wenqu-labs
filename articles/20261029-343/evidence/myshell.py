#!/usr/bin/env python3
"""命令之源：一个最小但功能完整的 Unix Shell。

支持：
  - 外部命令（fork + execvp）
  - 内置命令：cd / exit / export / pwd
  - 管道：cmd1 | cmd2 | cmd3
  - 重定向：< file  > file  >> file  2> file
  - 后台作业：cmd &
  - 信号：Ctrl+C 只杀前台进程，Ctrl+Z 挂起前台作业

交互：        python3 myshell.py
单条：        python3 myshell.py -c "echo hi | tr a-z A-Z"
"""
import os
import sys
import signal

# ---------------- 词法解析 ----------------

def tokenize(line):
    """把一行命令拆成 token，保留 | < > >> 2> & 控制符。"""
    toks = []
    i, n = 0, len(line)
    buf = []
    while i < n:
        c = line[i]
        if c in " \t":
            if buf:
                toks.append("".join(buf)); buf = []
            i += 1
        elif c in "|&<>" or (c == "2" and i + 1 < n and line[i+1] == ">"):
            if buf:
                toks.append("".join(buf)); buf = []
            if c == "2":
                toks.append("2>"); i += 2
            elif c == ">" and i + 1 < n and line[i+1] == ">":
                toks.append(">>"); i += 2
            else:
                toks.append(c); i += 1
        elif c in "'\"":
            quote = c
            if buf:
                toks.append("".join(buf)); buf = []
            i += 1
            while i < n and line[i] != quote:
                buf.append(line[i]); i += 1
            i += 1
            toks.append("".join(buf)); buf = []
        else:
            buf.append(c); i += 1
    if buf:
        toks.append("".join(buf))
    return toks


def parse(toks):
    """把 token 流组织成 pipeline 描述。"""
    cmds, redir, background = [], {}, False
    cur, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t == "|":
            if cur:
                cmds.append(cur); cur = []
        elif t == "&":
            background = True
        elif t in (">", ">>", "<", "2>"):
            target = toks[i+1] if i + 1 < len(toks) else None
            redir[t] = target
            i += 1
        else:
            cur.append(t)
        i += 1
    if cur:
        cmds.append(cur)
    return {"cmds": cmds, "redir": redir, "background": background}


# ---------------- 内置命令 ----------------

def builtin_cd(args):
    target = args[1] if len(args) > 1 else os.environ.get("HOME", "/")
    try:
        os.chdir(os.path.expanduser(target))
    except OSError as e:
        print(f"cd: {e.strerror}: {target}", file=sys.stderr)


def builtin_export(args):
    for arg in args[1:]:
        if "=" in arg:
            k, v = arg.split("=", 1)
            os.environ[k] = v


def builtin_pwd(args):
    print(os.getcwd())


def builtin_exit(args):
    sys.exit(int(args[1]) if len(args) > 1 else 0)


BUILTINS = {"cd": builtin_cd, "export": builtin_export,
            "pwd": builtin_pwd, "exit": builtin_exit}


# ---------------- 执行 ----------------

def apply_redir(redir):
    for op, target in redir.items():
        if target is None:
            continue
        if op == "<":
            fd = os.open(target, os.O_RDONLY)
            os.dup2(fd, 0); os.close(fd)
        elif op in (">", ">>"):
            flags = os.O_WRONLY | os.O_CREAT
            flags |= os.O_TRUNC if op == ">" else os.O_APPEND
            fd = os.open(target, flags, 0o644)
            os.dup2(fd, 1); os.close(fd)
        elif op == "2>":
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
            os.dup2(fd, 2); os.close(fd)


def exec_pipeline(pipeline):
    cmds, redir, background = pipeline["cmds"], pipeline["redir"], pipeline["background"]
    if not cmds:
        return

    if len(cmds) == 1 and cmds[0][0] in BUILTINS and not redir and not background:
        BUILTINS[cmds[0][0]](cmds[0])
        return 0

    pids, prev_read = [], None
    for idx, argv in enumerate(cmds):
        r, w = os.pipe() if idx < len(cmds) - 1 else (None, None)
        pid = os.fork()
        if pid == 0:
            signal.signal(signal.SIGINT, signal.SIG_DFL)
            signal.signal(signal.SIGTSTP, signal.SIG_DFL)
            if prev_read is not None:
                os.dup2(prev_read, 0); os.close(prev_read)
            if r is not None:
                os.close(r); os.dup2(w, 1); os.close(w)
            apply_redir(redir)
            try:
                os.execvp(argv[0], argv)
            except FileNotFoundError:
                print(f"myshell: command not found: {argv[0]}", file=sys.stderr)
                os._exit(127)
        pids.append(pid)
        if prev_read is not None:
            os.close(prev_read)
        if r is not None:
            os.close(w)          # 父进程必须关掉写端，否则下游读不到 EOF
            prev_read = r
        else:
            prev_read = None

    if background:
        print(f"[{len(pids)}] {pids[-1]}")
        return

    last_status = 0
    for pid in pids:
        try:
            _, status = os.waitpid(pid, 0)
            if os.WIFEXITED(status):
                last_status = os.WEXITSTATUS(status)
        except ChildProcessError:
            pass
    return last_status


# ---------------- REPL ----------------

def main():
    signal.signal(signal.SIGINT, signal.SIG_IGN)

    if len(sys.argv) >= 3 and sys.argv[1] == "-c":
        sys.exit(exec_pipeline(parse(tokenize(sys.argv[2]))) or 0)

    interactive = sys.stdin.isatty()
    while True:
        try:
            if interactive:
                sys.stdout.write(os.getcwd() + " $ "); sys.stdout.flush()
            line = sys.stdin.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            exec_pipeline(parse(tokenize(line)))
        except KeyboardInterrupt:
            print()
            continue
        except EOFError:
            break


if __name__ == "__main__":
    main()
