#!/usr/bin/env python3
"""
v02 (rev): 敏感性分析 —— 不做单点结论，画"附加损耗 × 天线增益"的可行性地图。
动机：v01 理想自由空间给 283 km，粗暴加 -41 dB 修正后落到 80 m。两端都不成立，
说明结论对假设极度敏感。工程上唯一诚实的答法是给边界，而不是给一个数。
"""
import math
k = 1.380649e-23

def fspl_db(d_km, f_ghz):
    return 20*math.log10(d_km) + 20*math.log10(f_ghz) + 92.45

F_GHz    = 14.25
EIRP_DBW = 38.2      # 星链终端 Ku 上行 EIRP 上限（转引自 496 文所引 FCC 文件，未一手核实）
G_MAIN   = 35.3      # 50cm 平板 @14GHz 理论增益 10log10(0.6*(pi*D/lam)^2)
SIDE     = -2.0      # 远旁瓣增益（同上转引）
EIRP_SIDE = EIRP_DBW - G_MAIN + SIDE   # 地面方向等效 EIRP

T_SYS = 175.1        # 100K 天线 + 1dB NF
def noise_dbw(bw): return 10*math.log10(k*T_SYS*bw)

def d_max_km(extra_loss_db, g_rx_dbi, bw_hz, snr_req_db=10.0):
    """给定附加损耗与天线增益，求 SNR=snr_req 时的最大距离"""
    N = noise_dbw(bw_hz)
    num = EIRP_SIDE - extra_loss_db + g_rx_dbi - (N + snr_req_db) - 20*math.log10(F_GHz) - 92.45
    return 10**(num/20)

print("="*78)
print("v02 · 探测能力敏感性分析")
print("="*78)
print(f"\n固定参数：f={F_GHz} GHz, 终端 EIRP={EIRP_DBW} dBW, 主波束={G_MAIN} dBi,")
print(f"          远旁瓣={SIDE} dBi → 地面方向等效 EIRP = {EIRP_SIDE:.1f} dBW = {EIRP_SIDE+30:.1f} dBm")
print(f"          T_sys={T_SYS} K, 检测门限 SNR≥10 dB")

print(f"\n{'='*78}")
print("表1 · 全带宽（240 MHz）检测：附加损耗 × 监测天线增益 → 探测半径 (km)")
print(f"{'='*78}")
losses = [0, 10, 20, 30, 40]
gains  = [5, 15, 20, 30, 40, 50]
print(f"{'附加损耗':<12}" + "".join(f"{g} dBi".rjust(11) for g in gains))
print("-"*78)
for L in losses:
    row = f"{L:>4} dB      "
    for g in gains:
        d = d_max_km(L, g, 240e6)
        row += (f"{d:.2f}".rjust(11) if d >= 0.01 else "<0.01".rjust(11))
    print(row)

print(f"\n{'='*78}")
print("表2 · 窄带（1 MHz，需先验频点）检测：同样矩阵")
print(f"{'='*78}")
print(f"{'附加损耗':<12}" + "".join(f"{g} dBi".rjust(11) for g in gains))
print("-"*78)
for L in losses:
    row = f"{L:>4} dB      "
    for g in gains:
        d = d_max_km(L, g, 1e6)
        row += (f"{d:.2f}".rjust(11) if d >= 0.01 else "<0.01".rjust(11))
    print(row)

print(f"\n{'='*78}")
print("表3 · 灵敏度归因：每个因素值多少 dB")
print(f"{'='*78}")
bw_gain_1M   = 10*math.log10(240e6/1e6)
bw_gain_100k = 10*math.log10(240e6/100e3)
g20_to_g40   = 20.0
items = [
    ("全带宽 → 1 MHz 窄带",              bw_gain_1M,   "需要指纹库先告诉你在哪个子载波"),
    ("全带宽 → 100 kHz 窄带",            bw_gain_100k, "同上，且要求更长的积累时间"),
    ("天线 20 → 40 dBi",                 g20_to_g40,   "抛物面成本 + 需要指向跟踪"),
    ("终端从满功率回退 10 dB",            -10.0,        "反向：真实场景常不满功率"),
    ("城区非视距附加 20 dB",              -20.0,        "反向：这是最大的减法"),
    ("城区非视距附加 30 dB",              -30.0,        "反向：深层室内/船体内"),
]
for name, db, note in items:
    factor = 10**(db/20)
    print(f"  {name:<28} {db:>+7.1f} dB   距离×{factor:>7.2f}   {note}")

print(f"\n{'='*78}")
print("结论（写给决策层看的三句话）")
print(f"{'='*78}")
print(f"""
1. 探测能力不取决于一个数字，而取决于'附加损耗'这一个变量。
   同一套设备，视距条件下可覆盖数十公里，非视距/城区条件下可能只剩几百米。
   差异达 {10*math.log10(d_max_km(0,40,240e6)/d_max_km(30,40,240e6)):.0f} dB，等效距离比 {d_max_km(0,40,240e6)/d_max_km(30,40,240e6):.0f}:1。

2. 前两篇文章的'30-200 米定位精度'说的是 TDOA 解算精度，
   前提是'三个站都收到了信号'。本文补的是这个前提：能不能收到，取决于视距。
   精度和覆盖是两件事，前者是几何问题，后者是功率问题——不能混为一谈。

3. 唯一能同时改善覆盖与成本的技术是窄带检测（+{bw_gain_1M:.0f} dB @1MHz），
   但它的前提正是'信号指纹库'。这解释了为什么专用探测器（SZMDSL105 类）
   的价值不在天线大小，而在'我知道该在哪个频点、用什么图案去相关'。
""")
print("⚠️ 假设敏感性声明：-2 dBi 旁瓣与 38.2 dBW EIRP 均转引自前文所引 FCC 文件，")
print("   本脚本未获得原始文件核实；G_MAIN=35.3 dBi 为 50cm 平板理论值。")
print("   若旁瓣实测为 -6 dBi，全表距离乘 0.5；若为 +2 dBi，乘 2。")
