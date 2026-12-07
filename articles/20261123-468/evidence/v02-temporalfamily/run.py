"""Lab 2: 验证 deterministic() 的『时域族』判定分支（frozen / planar / mostly_static / dynamic）。

deterministic() 用 .get 读取特征字典，可以只喂关键特征键。观察每一族被分到哪个标签方向，
以及它给出的中文证据句。不跑代码，无法确知阈值和分支命中情况。
"""
import sys
from pathlib import Path

REPO = Path("/home/yuanwu/zhihu-wiki/.build/rea-video")
sys.path.insert(0, str(REPO))

import rea_video.classify as c  # noqa: E402


def run(tag, feats, fps=30.0):
    probs, ev, facts = c.deterministic(feats, fps=fps)
    top = sorted(probs.items(), key=lambda kv: -kv[1])[:3]
    print(f"\n## {tag}")
    print(f"   temporal_family = {facts['temporal_family']}")
    print("   probs:", "  ".join(f"{k}:{v:.2f}" for k, v in top))
    for e in ev[:2]:
        print("   evidence:", e[:120])


def main():
    # 冻结：几乎所有相邻帧逐像素重复，首尾帧差很小
    run("冻结画面（渲染纹理 → 代码卡片）", {
        "dup_ratio": 0.97, "pair_mad_p90": 0.1, "moving_pair_ratio": 0.0,
        "start_end_mad": 0.2, "flat_ratio": 0.6, "palette95": 18, "axis_edge_ratio": 0.5,
        "zero_pixel_ratio": 0.95, "temporal_noise": 0.02, "noise_sigma": 1.4,
    })
    # 整图刚体推拉（Ken Burns）：kenburns_score 高
    run("整图刚体推拉（一张图做 Ken Burns）", {
        "dup_ratio": 0.05, "kenburns_score": 0.8, "rigid_inlier_ratio": 0.97,
        "rigid_residual": 0.3, "zoom_per_s": 0.03, "pan_px_per_s": 4.0,
        "flat_ratio": 0.1, "palette95": 6000, "axis_edge_ratio": 0.2, "noise_sigma": 1.2,
    })
    # 动态、渲染纹理（代码/模板）
    run("动态 + 渲染纹理（代码/模板动效）", {
        "dup_ratio": 0.0, "moving_pair_ratio": 0.9, "kenburns_score": 0.0,
        "flat_ratio": 0.55, "palette95": 30, "axis_edge_ratio": 0.5,
        "zero_pixel_ratio": 0.95, "temporal_noise": 0.02, "noise_sigma": 0.5,
        "tex_fine": 0.01,
    })
    # 动态、照片纹理
    run("动态 + 照片纹理（疑似实拍/AI）", {
        "dup_ratio": 0.0, "moving_pair_ratio": 0.9, "kenburns_score": 0.0,
        "flat_ratio": 0.05, "palette95": 512, "axis_edge_ratio": 0.1,
        "zero_pixel_ratio": 0.1, "temporal_noise": 1.2, "noise_sigma": 1.6,
        "tex_fine": 0.2,
    })


if __name__ == "__main__":
    main()
