# wenqu-labs

问渠写作技能（write-tech-tutorial / write-zhihu-tech / digest-paper / write-paper）代码实证产物的归档仓库。

## 背景写文章技能的代码实证（labs/evidence）、源码深潜克隆（src/repo/typescript-src）会占用数 GB 磁盘。本仓库是这些产物的云端归档；本地任务目录转存成功后即清除源码（保留 out.log 等小证据供正文「实测」回指）。

## 布局

```
articles/<date>-<taskId>/{labs,src,repo,evidence,typescript-src}
papers/<slug>/labs
MANIFEST.md
```

已剥离可再生垃圾：node_modules/.git/dist/build/.next/target/__pycache__/.venv/coverage。

## 上传 / 下载 / 查看

脚本位于 zhihu-wiki `web-system/scripts/wenqu-labs/`：

```bash
# 上传并清除本地（push 成功后才清；失败可续传）
push-artifacts.sh [--task 20261102/384] [--dry-run] [--no-clean]

# 查看
pull-artifacts.sh list
pull-artifacts.sh show 20261102-384

# 下载到本地复跑
pull-artifacts.sh pull 20261102-384 /tmp/review-384

# 定期清扫可再生垃圾（crontab 每周日）
cleanup-article-dirs.sh [--dry-run]
```
