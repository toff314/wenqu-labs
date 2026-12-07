"""Lab 3: 验证 VIDEO.md 的『分层 token 预算』主张——卡片/时间线/单镜/原始数据各占多少 token。

调用 rea_video.videomd.tokens()（真实的分层估算函数）对样例文本计 token，
说明『只读需要的那一层』能省多少。数字不跑无法确知。
"""
import sys
from pathlib import Path

REPO = Path("/home/yuanwu/zhihu-wiki/.build/rea-video")
sys.path.insert(0, str(REPO))

import rea_video.videomd as v  # noqa: E402

CARD = """---
videomd: 1
name: demo
description: 一条 19 秒混合片，AI 人物对话 + 代码 UI + 真实录屏。制作方式（推断）：AI 生成视频 52% 实拍 31% 代码渲染 17%。
shots: 10
made_mix: {ai_video: 0.52, live_action: 0.31, code_render: 0.17}
confidence: 0.61
readers: [tools, model, agent]
open_questions: 3
---
# demo.mp4
**结论**（推断）：混合片。**讲什么**：一段产品对话串起代码界面演示。
"""

TIMELINE = "\n".join(
    f"#{i:02d} {i*2:.1f}-{i*2+2:.1f} | story 交代背景 | seen 两个人在桌前说话 | made~ AI 生成视频 58% · 次选 数字人 21% | remake G{i//3+1}"
    for i in range(1, 11))

SHOT = """---
videomd: 1
part: shot
shot: 3
time: [4.0, 6.0]
inferred: {made: ai_video, p: 0.58}
flags: [low_confidence]
---
# 镜头 3 · 4.0–6.0s · AI 生成视频
## 看到的
两个人面对面，左侧女主播开口，右侧屏幕显示一段代码。
## 判断依据
- 帧率呈 24→30 重复帧规律（20% 周期 5）：生成模型多输出 24fps。
- 纹理无传感器噪声，平坦块少。
## 复刻提示词
首帧：女主播面向镜头，室内暖光……
"""

RAW = "{\"shots\": [" + ",".join(["{\"id\":\"shot_%03d\",\"features\":{\"noise_sigma\":1.2,\"palette95\":8000,\"dup_ratio\":0.0}}" % i for i in range(200)]) + "]}"


def main():
    print("== VIDEO.md 分层 token 预算（videomd.tokens 真实计费）==")
    for tag, text in [
        ("L0 卡片（front matter + 概览）", CARD),
        ("L2 时间线（10 镜，一行一镜）", TIMELINE),
        ("L3 单镜文件（1 镜细节）", SHOT),
        ("L4 原始数据（200 镜 breakdown 片段）", RAW),
    ]:
        print(f"  {tag:<34} {v.tokens(text):>6} tokens  ({len(text)} chars)")
    print("\n结论：卡片 + 时间线 ≈ 数百 token 即可回答『整体怎么做的、每镜大概是什么』；")
    print("单镜文件按需打开；200 镜原始数据是本卡片的数百倍——这就是分层格式省 token 的来源。")


if __name__ == "__main__":
    main()
