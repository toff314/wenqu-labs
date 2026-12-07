# labs REPORT — RTK 压缩账本

环境见 `env.txt`。实测二进制 rtk 1.1.0；源码快照 develop@63b8c3e。

## lab-01-grep：grep 输出的两套契约

- **问题**：同一份 90 条 grep 匹配，CLI pipe filter 与真实 PostToolUse grep-group 的节省是否一致？
- **代码**：`lab-01-grep/run.sh`（生成 3 文件 × 30 匹配，分别走 `rtk pipe -f grep` 与 `rtk hook claude`）。
- **输出**：`lab-01-grep/out.log`。raw 15,903 B → pipe 2,758 B（82.7%）→ hook 7,521 B（52.7%）。
- **结论**：CLI filter 每文件截断 10 条（有损、激进）；posthook grep-group 90 条全发（无损、保守）。同一目标，两套契约。
- **边界**：fixture 用了绝对路径，真实 Grep 路径通常更短，百分比会变；机制不变。

## lab-02-toon：TOON 的 shape gate

- **问题**：TOON 是否对所有 JSON 都更省？嵌套数据会怎样？
- **代码**：`lab-02-toon/run.sh`（120 项扁平数组 vs 120 项嵌套对象；真实 PostToolUse Read event；另跑 minify-json 基线）。
- **输出**：`lab-02-toon/out.log`。flat: 3,485 → 1,164 token（66.6%），minify 基线 2,405（31.0%）；nested: 3,755 → 1,234 token（67.1%），minify 基线 1,223（67.4%）。
- **结论**：TOON 只在同构扁平数组上赢；嵌套数据主动退回 minified JSON，不强行编码。
- **边界**：数据形状不同结论会变；TOON 的收益依赖字段数与重复度。

## lab-03-log：聚合与相邻去重

- **问题**：日志压缩的收益来自哪里？“去重”是否会跨距离合并？
- **代码**：`lab-03-log/run.sh`（8.9KB / 178KB 日志；40 行相邻重复 vs 40 组交错重复跑 term chain）。
- **输出**：`lab-03-log/out.log`。8,910 → 203 B（97.72%）；178,200 → 214 B（99.88%）；相邻重复 608 → 28 B（95.4%）；交错重复 800 → 800 B（0%）。
- **结论**：log filter 按级别聚合 + `[×N]` 计数；dedup 只合并相邻重复，跨距离去重被故意放弃以保结构。
- **边界**：如果错误内容互不相同，聚合不会这么高；顺序和唯一计数是保留的。

## lab-04-cap：尾偏置截断与 recall

- **问题**：1001 行输出被截断后，末尾 error 是否保留？中间内容能否找回？
- **代码**：`lab-04-cap/run.sh`（1000 条 info + 1 条 error；真实 Bash PostToolUse event）。
- **输出**：`lab-04-cap/out.log`。24,920 → 6,257 B（74.9%，6,230 → 1,565 token）；保留 head 50 + tail 200，`[751 lines elided]`，末尾 error 在；`rtk recall <hash> --from 500` 取回第 499–504 行。
- **结论**：cap 是尾偏置，不是去尾；lossy 步骤配 recall，信息可恢复。
- **边界**：如果错误不在末尾，尾偏置也会漏；此时应避免对这类命令启用 cap，或用 recall 取全文。

## 复现

```bash
cd labs/lab-01-grep && ./run.sh > out.log 2>&1
cd ../lab-02-toon && ./run.sh > out.log 2>&1
cd ../lab-03-log && ./run.sh > out.log 2>&1
cd ../lab-04-cap && ./run.sh > out.log 2>&1
```

依赖：bash、python3、rtk ≥ 1.1.0。`run.sh` 内可用 `RTK_BIN` 覆盖二进制路径。
