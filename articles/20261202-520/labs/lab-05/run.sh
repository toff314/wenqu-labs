#!/usr/bin/env bash
# docker stop 统一发 SIGTERM（nginx 基础镜像已改 STOPSIGNAL SIGTERM，-t 4 后 SIGKILL）
set -u
run_case() {
  local name="$1"; local note="$2"; shift 2
  docker rm -f "$name" >/dev/null 2>&1
  timeout 30 docker run -d --name "$name" "$@" >/dev/null 2>&1
  sleep 1
  local t0 t1 dur out file graceful
  t0=$(date +%s.%N); docker stop -t 4 "$name" >/dev/null 2>&1; t1=$(date +%s.%N)
  dur=$(awk "BEGIN{printf \"%.2f\", $t1-$t0}")
  out=$(docker logs "$name" 2>&1)
  file=$(docker cp "$name":/var/log/app.log - 2>/dev/null | tar -xO 2>/dev/null)
  graceful="NO"; echo "$out$file" | grep -q "graceful done" && graceful="YES"
  echo "### $name | $note"
  echo "    docker stop took ${dur}s | graceful_done=${graceful}"
  [ -n "$out" ]  && echo "$out"  | sed 's/^/    out| /'
  [ -n "$file" ] && echo "$file" | sed 's/^/    file| /'
  docker rm -f "$name" >/dev/null 2>&1
}
echo "# 镜像：sigterm-lab(lab基础,scratch) / sigterm-sh(nginx:alpine, STOPSIGNAL=SIGTERM)"
run_case direct      "CMD=/app，应用直接做 PID1（推荐）"                        sigterm-lab:local /app
run_case sh-simple   "sh -c '/app'（单条命令，busybox 直接 exec）"              --entrypoint /bin/sh sigterm-sh:local -c '/app'
run_case sh-exec     "sh -c 'exec /app'（exec 修法）"                          --entrypoint /bin/sh sigterm-sh:local -c 'exec /app'
run_case sh-redirect "sh -c '/app > log 2>&1'（单条+重定向，busybox 仍 exec）"  --entrypoint /bin/sh sigterm-sh:local -c '/app > /var/log/app.log 2>&1'
run_case sh-ampwait  "sh -c '/app & wait'（& 强制 fork，SIGTERM 被 shell 吞）"  --entrypoint /bin/sh sigterm-sh:local -c '/app & wait'
run_case sh-multi    "sh -c '/app; echo exited'（多命令强制 fork，同样被吞）"  --entrypoint /bin/sh sigterm-sh:local -c '/app; echo exited'
run_case sh-trap     "sh -c '/app & trap只kill'（转发但不等子进程）"            --entrypoint /bin/sh sigterm-sh:local -c '/app & pid=$!; trap "kill -TERM $pid" TERM; wait $pid'
run_case sh-trap2    "sh -c '/app & trap{kill;wait}'（正确修法）"                --entrypoint /bin/sh sigterm-sh:local -c '/app & pid=$!; trap "kill -TERM $pid; wait $pid; exit 0" TERM; wait $pid'
run_case sh-init-amp "--init(tini)+'/app & wait'（tini 只转发给 sh，仍被吞）"   --init --entrypoint /bin/sh sigterm-sh:local -c '/app & wait'
