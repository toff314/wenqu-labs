# VERIFY.md — A2.5 一手验证清单（topic_type=technical，要求 ≥2 条可实跑验证）

## v01：LLM 亲自接受鹈鹕测试（核心一手证据）
- 目录：v01-llm-attempt/（run.sh / out.log / pelican-kimi-2026.svg / pelican-kimi-2026.png）
- 方法：本 Agent（Kimi）按 Simon 原版 prompt「Generate an SVG of a pelican riding a bicycle」一次性盲写 SVG（无视觉反馈、无迭代），rsvg-convert 渲染验收
- 结果：渲染 exit=0；3949 字节、8 circle/20 line/7 path/23 注释
- 观察（与文献模式对照）：
  1. 鸟身体像鹅/鸭而非鹈鹕（呼应 HF 探针：GLM-5.2 的鹈鹕 20 次里仅 9 次被认成 pelican、最常认成 goose）
  2. 喙朝右（呼应 Dylan Castillo 实验：21/21 鹈鹕骑车全部朝右）
  3. 自带太阳（呼应社区对背景元素的观察）
  4. 腿长比例失调、鸟「站」在车上而非「骑坐」
  5. 23 条注释——呼应 Simon「模型几乎都会写 SVG 注释，泄露意图」

## v02：几何约束审计脚本（量化验证）
- 目录：v02-geometry-audit/（audit.py / run.sh / out.log）
- 方法：解析 SVG 提取 circle/line/ellipse/path，检查社区共识的自行车可识别性约束（等大双轮/共面/辐条/车架/身体/喙朝向）
- 关键输出（对 v01 的审计）：
  - [PASS] 两个轮子等大 r=70/70；[PASS] 两轮同高 cy 差 0
  - [INFO] 轮距/轮径 = 2.14（真实自行车约 1.0–1.2）→ 模型画对了「两个轮」但比例拉长近一倍——定量证实「几何约束满足、比例感缺失」
  - [PASS] 每轮 4-5 根辐条；[PASS] 大椭圆身体存在；[INFO] 喙朝右
- audit exit=0

## v03：2024 历史 SVG 渲染对比（时间维度验证）
- 目录：v03-historical-render/（run.sh / out.log / 3×svg+png / tree.json）
- 来源：github.com/simonw/pelican-bicycle 官方仓库（main 分支 tree API 确认 22 个 SVG）
- 样本与审计结果：
  1. gpt-3.5-turbo（2024 垫底）：黑色团块+悬浮喙，审计 [FAIL] 0 个轮子——「连自行车都没画」
  2. claude-3-5-sonnet-20240620（2024-10 Simon 盛赞）：鸭子感鸟+标准三角车架，轮距/轮径=1.43，每轮仅 1 辐条，喙部 path 0 条（无喉囊）
  3. gemini-exp-1206（2024 末）：白鸭+带辐条车轮，轮距/轮径=1.67，身体用 path 非椭圆
- 对比结论（2024→2026 一手证据链）：三个 2024 样本 + 一个 2026 样本全部喙朝右；2024 样本鸟形更像鸭、2026 样本（v01）首次出现可辨认喉囊；轮距比例 1.43→1.67→2.14 反而越拉越长（有趣的反直觉发现：结构复杂度上升≠比例感上升）
- 下载小插曲：gpt-3.5-turbo 首次下载 SSL 失败（exit=35），代理切换后成功（623 字节）——out.log 有记录

## 证据强度自评
- 满足 technical 硬门槛：3 条 labs 全部含 run.sh + out.log，可复跑
- 局限（写入文章「诚实声明」）：单模型单样本、我的渲染审美判断为主观、v03 仅 3/22 抽样

## 实跑中发现的问题（问题维度记录）
1. v01 实测暴露的问题：生成鸟形更像鹅/鸭而非鹈鹕（喉囊不明显）、轮距/轮径=2.14 比例失调、鸟呈站立姿态而非骑坐、腿长失真——单样本即复现文献记载的「语义像鹅」模式
2. v03 下载问题：gpt-3.5-turbo.svg 首次经代理下载 SSL 失败（curl exit=35，SSL_ERROR_SYSCALL），切换代理节点后成功；open 日志已记录
3. 审计脚本局限：audit.py 以「半径≥30 的圆」识别轮子，对 gemini-exp-1206 这类 r=30 的样本刚好压线，更小轮的样本会漏检（WARN 而非 FAIL 的设计原因）
4. 渲染环境差异：rsvg-convert 对 SVG 1.1 特性支持良好，但历史 SVG 未声明 width/height 时按 viewBox 渲染，与浏览器表现可能不同
