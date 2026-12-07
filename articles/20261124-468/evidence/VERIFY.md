# VERIFY：一手验证记录（topic_type = technical）

仓库：`JuneYaooo/rea-video`，克隆于 `2026-11-23`，HEAD `c716234`。
环境：Python 3.12.12、numpy 2.4.6（见 `env.txt`）。
运行方式：把真实源码模块放到 `sys.path` 直接导入，不做改动；每个 lab 目录含独立的 `run.py` 脚本与 `out.log` 输出。所有结论都能用文末命令复现。

> 说明：完整 `decompose` 需要 ffmpeg + 媒体 + 首次下载的人声/音效分离模型，本机不具备，
> 因此本轮验证聚焦「纯 Python、可确定判定」的核心：融合函数、时域族判定、VIDEO.md 分层 token。
> 涉及像素解码的准确率数字一律标注来源为「官方 eval/RESULTS.md」，不冒充实测。

## V01 融合的两个硬约束与「先判大类、再判细类」
- 断言 A：画面冻结（family=frozen）时，即使看图方（VLM）说「AI 视频」，结论仍应是静帧/代码类。
- 断言 B：`decide()` 的置信度按「组」求和，所以 AI 视频 34% + 数字人 27% = 生成类 61%，胜过实拍的 39%。
- 断言 C：`DET_WEIGHT` 对 live/ai/cg_3d 只有 0.6，对 static_hold 高到 1.6 —— 这是「实拍/AI/3D 主要交给看图方」的数值来源。
- 方法：`cd evidence && python3 v01-fusion/run.py`
- 真实输出（节选）：
  - `det=静态帧0.9 vlm=AI视频1.0 family=frozen -> static_hold (69%) | static_hold:0.694 ai_video:0.176 ...`
  - `仅工具的细类概率(AI35+数字人27 vs 实拍39) -> ai_video (61%) | live_action:0.390 ai_video:0.340 avatar:0.270`
  - `det=实拍0.6 vlm=AI1.0 -> ai_video (99%)`；`det=代码0.6 vlm=AI1.0 -> ai_video (79%)`
- 结论：A 成立（冻结约束把 AI 视频的概率从 1.0 压到 0.176）；B 成立；C 成立（同一份看图意见落在「代码」底子上只到 79%，落在「实拍」底子上到 99%，说明底子权重不同）。
- 额外发现（诚实记录）：planar 约束是乘 0.2 的「软约束」，不是归零——`det=静图推拉0.95 vlm=实拍1.0 family=planar` 仍得到 `live_action:0.496 still_motion:0.450`，看图方极强时能翻盘。原文称「整图推拉不能判实拍」，实测是「很难判、但不是绝对」。

## V02 时域族判定分支（deterministic）
- 断言：`deterministic()` 用「重复帧比例 / 首尾帧差 / 刚体拟合 / 纹理」把镜头先分进 frozen / planar / mostly_static / dynamic 四族，再落到标签。
- 方法：`python3 v02-temporalfamily/run.py`
- 真实输出：四组分别得到 `temporal_family = frozen`（code_render 0.85）、`planar`（still_motion 0.83）、`dynamic`+渲染纹理（code_render 0.73）、`dynamic`+照片纹理（live_action 0.67），并各自打印了中文证据句。
- 结论：成立。照片纹理+传感器噪声会把 jitter 推向实拍（live_action 0.67）；同一 dynamic 族里，渲染纹理与照片纹理由 `flat_ratio / palette95 / axis_edge_ratio` 分开。
- 修复记录：最初给 palette95=9000 触发 `math.exp` 溢出 `OverflowError`（`_sig((20-pal)/3)` 指数过大）。这本身就是一条真实「在场」证据：该函数假定 palette95 是量化后的小整数（真实特征不会到 9000），滥用会炸。改 512 后正常。

## V03 VIDEO.md 分层 token 预算
- 断言：VIDEO.md 的分层设计能让 agent「只读需要的一层」，卡片+时间线是数百 token 量级，远小于原始 breakdown。
- 方法：`python3 v03-videomd-tokens/run.py`（调用真实 `rea_video.videomd.tokens()`）
- 真实输出：L0 卡片 **111** tokens；L2 时间线（10 镜）**329**；L3 单镜 **119**；L4 原始数据（200 镜片段）**4104**（≈ 卡片的 37 倍）。
- 结论：成立。「先读卡片、要细节再开文件」在 token 上是数量级的节省。

## 复现
```bash
cd /home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261123/468/evidence
python3 v01-fusion/run.py
python3 v02-temporalfamily/run.py
python3 v03-videomd-tokens/run.py
```

## 边界与局限
- 本轮只验证了纯 Python 的判定与格式层；像素解码、切镜检测、VLM 调用、人声/音效分离需要 ffmpeg、媒体文件与首次下载模型，本机不具备，未实测。
- 正文中所有「准确率 / 混淆 / 分档」数字均标注来源为官方 `eval/RESULTS.md`，属官方评测而非本文实测，请按「官方评测」理解。
- 三个 lab 的输入是人工构造的特征分布/样例文本，用来说明「函数在给定输入下如何决策」，不等同于真实视频端到端跑出来的结果。
- V02 的 palette95=9000 会触发 `math.exp` 溢出，说明 `_sig()` 假定输入是量化后的小整数；这是真实边界，不是 bug 报告。
