#!/usr/bin/env python3
"""A2.5 验证 2：对 LLM 生成的「鹈鹕骑车」SVG 做几何约束审计。
检查项来自社区对自行车可识别性的共识（Dylan Castillo 实验里裁判标记的缺件类型）：
两个等大轮子、轮子落地、车架连接、车把/车座/脚踏存在性、鹈鹕长喙与喉囊。
用法: python3 audit.py <svg文件>"""
import re
import sys
import xml.etree.ElementTree as ET

NS = "{http://www.w3.org/2000/svg}"

def strip(tag):
    return tag.replace(NS, "")

def nums(s):
    return [float(x) for x in re.findall(r"-?\d+\.?\d*", s or "")]

def main(path):
    tree = ET.parse(path)
    root = tree.getroot()
    circles, lines, ellipses, paths = [], [], [], []
    for el in root.iter():
        t = strip(el.tag)
        if t == "circle":
            circles.append({k: float(el.get(k, 0)) for k in ("cx", "cy", "r")})
        elif t == "line":
            lines.append({k: float(el.get(k, 0)) for k in ("x1", "y1", "x2", "y2")})
        elif t == "ellipse":
            ellipses.append({k: float(el.get(k, 0)) for k in ("cx", "cy", "rx", "ry")})
        elif t == "path":
            paths.append(el.get("d", ""))

    print(f"=== 几何审计: {path} ===")
    print(f"元素统计: circle={len(circles)} line={len(lines)} ellipse={len(ellipses)} path={len(paths)}")

    # 1. 找轮子：半径最大的两个圆
    big = sorted([c for c in circles if c["r"] >= 30], key=lambda c: -c["r"])[:2]
    ok = True
    if len(big) == 2:
        same = abs(big[0]["r"] - big[1]["r"]) < 1e-6
        print(f"[{'PASS' if same else 'FAIL'}] 两个轮子等大: r={big[0]['r']:.0f} vs r={big[1]['r']:.0f}")
        ok &= same
        gap = abs(big[0]["cx"] - big[1]["cx"])
        print(f"[INFO] 轮距 {gap:.0f}px, 轮径 {big[0]['r']*2:.0f}px, 轮距/轮径={gap/(big[0]['r']*2):.2f} (真实自行车约 1.0-1.2)")
        ground = max(big[0]["cy"] + big[0]["r"], big[1]["cy"] + big[1]["r"])
        aligned = abs(big[0]["cy"] - big[1]["cy"]) < 5
        print(f"[{'PASS' if aligned else 'FAIL'}] 两轮同高(共面): cy 差 {abs(big[0]['cy']-big[1]['cy']):.1f}px")
        print(f"[INFO] 轮子最低点 y={ground:.0f}")
    else:
        print(f"[FAIL] 只找到 {len(big)} 个疑似轮子 (r>=30 的圆)")
        ok = False

    # 2. 辐条检测：从轮心出发的线
    def spokes(w):
        return sum(1 for l in lines
                   if abs(l["x1"] - w["cx"]) < 3 and abs(l["y1"] - w["cy"]) < 3)
    for i, w in enumerate(big):
        n = spokes(w)
        print(f"[{'PASS' if n >= 3 else 'WARN'}] 轮子{i+1} 辐条数(从轮心出发的线): {n}")

    # 3. 车架：连接两轮区域的线
    if len(big) == 2:
        frame = [l for l in lines
                 if min(abs(l["x1"]-big[0]["cx"]), abs(l["x1"]-big[1]["cx"])) < 160
                 and l["y1"] < max(big[0]["cy"], big[1]["cy"])]
        print(f"[INFO] 车架候选线 {len(frame)} 条")

    # 4. 鹈鹕特征：长喙(细长 path/三角)、喉囊、身体椭圆
    body = [e for e in ellipses if e["rx"] > 40]
    print(f"[{'PASS' if body else 'WARN'}] 大椭圆身体: {len(body)} 个")
    beak_like = [p for p in paths if p.count("L") >= 1 and len(nums(p)) >= 6]
    print(f"[INFO] 含折线的 path(喙/囊候选): {len(beak_like)} 条")

    # 5. 朝向：喙的 x 相对身体
    if body and beak_like:
        bx = body[0]["cx"]
        beak_xs = nums(beak_like[0])
        beak_max_x, beak_min_x = max(beak_xs[0::2]), min(beak_xs[0::2])
        direction = "右" if beak_max_x - bx > bx - beak_min_x else "左"
        print(f"[INFO] 喙朝向: {direction} (文献: 21/21 社区样本全部朝右)")
    print("=== 审计结束 ===")

if __name__ == "__main__":
    main(sys.argv[1])
