"""Lab 1: 验证 classify.fuse() 的两个硬约束与 decide() 的『先判大类、再判细类』。

直接调用 rea-video 的真实融合函数，喂入人工构造的证据分布，观察输出。
这些数字（约束后概率被压到多少、置信度按组求和如何抬高）不跑代码无法确知。
"""
import sys
from pathlib import Path

REPO = Path("/home/yuanwu/zhihu-wiki/.build/rea-video")
sys.path.insert(0, str(REPO))

import rea_video.classify as c  # noqa: E402


def show(tag, probs):
    order = sorted(probs.items(), key=lambda kv: -kv[1])
    top = [f"{k}:{v:.3f}" for k, v in order if v >= 0.01][:4]
    label, conf = c.decide(probs)
    print(f"{tag:<46} -> {label} ({conf:.0%})  |  {'  '.join(top)}")


def main():
    print("== 常量：确定性层可信度权重 DET_WEIGHT / 看图权重 VLM_WEIGHT ==")
    for k in ("static_hold", "still_motion", "code_render", "live_action", "ai_video", "cg_3d", "avatar"):
        print(f"  {k:<12} {c.DET_WEIGHT[k]}")
    print(f"  VLM_WEIGHT   {c.VLM_WEIGHT}\n")

    # 1) frozen 约束：画面冻结，任何『视频生成类』标签应被压没
    det = {"static_hold": 0.9, "code_render": 0.1}
    vlm = {"ai_video": 1.0}  # 看图方硬说这是 AI 视频
    print("== 约束 1：画面冻结（frozen）时，看图方说 AI 视频 ==")
    show("det=静态帧0.9  vlm=AI视频1.0  family=frozen", c.fuse(det, vlm, "frozen"))

    # 2) planar 约束：整图刚体推拉，不能判实拍/数字人
    det2 = {"still_motion": 0.95}
    vlm2 = {"live_action": 1.0}
    print("\n== 约束 2：整图推拉（planar）时，看图方说实拍 ==")
    show("det=静图推拉0.95  vlm=实拍1.0  family=planar", c.fuse(det2, vlm2, "planar"))

    # 3) 双阶段：AI视频 + 数字人 同属 generated，不会被实拍分散
    print("\n== 双阶段判定：生成类(AI视频+数字人) vs 实拍 ==")
    no_fuse = {"ai_video": 0.34, "avatar": 0.27, "live_action": 0.39}
    show("仅工具的细类概率（AI35+数字人27 vs 实拍39）", no_fuse)
    print("  ^ 按 max 细类取，实拍 39% 胜；按『组的和』取，生成类 61% 胜（decide 即按组求和）")

    # 4) 可信度权重：确定性层对 code_render 权重高，对 live/ai 权重低
    print("\n== 权重差异：同一份看图意见，落在不同底子上结果不同 ==")
    show("det=代码0.6  vlm=AI1.0", c.fuse({"code_render": 0.6, "static_hold": 0.4}, {"ai_video": 1.0}, "mostly_static"))
    show("det=实拍0.6  vlm=AI1.0", c.fuse({"live_action": 0.6, "ai_video": 0.4}, {"ai_video": 1.0}, "dynamic"))


if __name__ == "__main__":
    main()
