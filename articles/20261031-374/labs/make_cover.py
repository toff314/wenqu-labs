#!/usr/bin/env python3
"""cover 降级生成：豆包服务连续失败时，用 PIL 绘制平面插画风格封面 (4:3, 1600x1200)"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 1200
img = Image.new("RGB", (W, H), "#F5F1E8")
d = ImageDraw.Draw(img)

def font(sz, weight="Bold"):
    paths = {
        "Bold": "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc",
        "Black": "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Black.ttc",
        "Regular": "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc",
    }
    import os
    p = paths.get(weight, paths["Regular"])
    if not os.path.exists(p):
        p = "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc"
    return ImageFont.truetype(p, sz)

# 背景色块（平面插画分层）
d.rectangle([0, 0, W, H], fill="#F5F1E8")
d.rectangle([0, 0, W, 340], fill="#4A90D9")          # 顶部蓝色带
d.rectangle([0, 340, W, 380], fill="#3B7BC0")

# 顶带标题
d.text((90, 80), "超级多数表决与协商程序", font=font(92, "Black"), fill="white")
d.text((90, 210), "从 3/4 门槛到可落地的程序设计", font=font(56, "Regular"), fill="#DCEAF9")

# 中央：长桌透视（梯形）
d.polygon([(250, 1150), (1350, 1150), (1150, 760), (450, 760)], fill="#C98A5B")
d.polygon([(250, 1150), (1350, 1150), (1330, 1110), (270, 1110)], fill="#B5774A")

# 记分牌：3/4
d.rectangle([640, 430, 960, 700], fill="#2C3E50", outline="#F39C12", width=10)
d.text((688, 455), "3/4", font=font(150, "Black"), fill="#F39C12")
d.rectangle([700, 650, 900, 668], fill="#E74C3C")

# 两侧举手的人群（简笔平面人物：圆头+矩形身体+手臂线）
def person(x, y, scale, skin, shirt, raised=True):
    r = int(34 * scale)
    d.ellipse([x - r, y - 2 * r - int(80 * scale), x + r, y - int(80 * scale)], fill=skin)
    d.rounded_rectangle([x - int(46 * scale), y - int(80 * scale), x + int(46 * scale),
                         y + int(70 * scale)], radius=int(20 * scale), fill=shirt)
    if raised:
        d.line([x - int(40 * scale), y - int(60 * scale), x - int(95 * scale), y - int(170 * scale)],
               fill=skin, width=int(16 * scale))
    else:
        d.line([x - int(40 * scale), y - int(60 * scale), x - int(80 * scale), y + int(10 * scale)],
               fill=skin, width=int(16 * scale))

shirts = ["#E74C3C", "#27AE60", "#F39C12", "#8E44AD", "#16A085", "#D35400"]
skins = ["#F1C27D", "#E0AC69", "#C68642", "#FFDBAC"]
xs = [150, 330, 520, 1080, 1270, 1450]
ys = [880, 830, 800, 800, 830, 880]
for i, (x, y) in enumerate(zip(xs, ys)):
    person(x, y, 1.15, skins[i % 4], shirts[i], raised=(i % 3 != 2))

# 底部标签
d.rectangle([0, 1130, W, H], fill="#2C3E50")
d.text((90, 1148), "民主协商 · 逐条反馈 · 差异化赛道 —— 一堂课给出的程序答案",
       font=font(40, "Regular"), fill="#F5F1E8")

out = "/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261031/374/cover.jpeg"
img.save(out, "JPEG", quality=92)
print("saved:", out)
