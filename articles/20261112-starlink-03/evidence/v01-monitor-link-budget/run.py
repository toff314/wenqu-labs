#!/usr/bin/env python3
"""
v01: 反向监测链路预算 —— 用第5讲 EPFD/链路预算族谱，算"监测站能收到多强"
断言：星链终端远旁瓣泄漏到地面的功率，落在监测站接收机灵敏度之上多少 dB？
不跑就算不出来：前两篇文章只引用结论（-2 dBi 旁瓣、EIRP 38.2 dBW），未做系统级预算。
"""
import math

C = 299_792_458.0  # m/s

def fspl_db(d_km, f_ghz):
    """自由空间路径损耗"""
    return 20*math.log10(d_km) + 20*math.log10(f_ghz) + 92.45

def dbm2dbw(x): return x - 30
def dbw2dbm(x): return x + 30

print("="*72)
print("v01 · 反向监测链路预算")
print("="*72)

# ---- 参数（全部来自一手口径）----
EIRP_DBW      = 38.2    # 星链终端 Ku 上行 EIRP 上限（FCC 文件 1094-EX-ST-2023，转引 496 文）
SIDELOBE_DBI  = -2.0    # 终端远旁瓣增益（SpaceX 提交 FCC 的 12GHz 干扰研究）
F_GHz         = 14.25   # Ku 上行中心频率（14.0–14.5 GHz）
BW_HZ         = 240e6   # 单波束占用带宽量级（Ku 上行 250 MHz 量级取中值）

# 监测站接收端
G_RX_DBI      = 40.0    # 40 dBi 抛物面（UT Austin radionavlab 同量级）
NF_DB         = 1.0     # 低噪放噪声系数
T_ANT_K       = 100.0   # 天线噪声温度（仰天低噪声；对照第5讲 Tsys 100K 口径）
T_SYS         = T_ANT_K + 290*(10**(NF_DB/10) - 1)

print(f"\n[1] 终端发射侧")
print(f"    EIRP 上限            = {EIRP_DBW} dBW = {dbw2dbm(EIRP_DBW):.1f} dBm")
print(f"    远旁瓣增益           = {SIDELOBE_DBI} dBi")
# 主波束增益未知，用 EIRP - 主波束增益 反推发射功率；但更实用的做法：
# 地面方向的有效辐射 = EIRP - (G_main - G_side)  ；G_main 取相控阵平板典型 34 dBi
G_MAIN_DBI = 35.3   # 口径与 v02 统一：50cm 平板 @14.25GHz 理论增益 10log10(0.6*(pi*D/lam)^2)
leak_db = G_MAIN_DBI - SIDELOBE_DBI
print(f"    主波束增益（典型）   = {G_MAIN_DBI} dBi")
print(f"    主/旁瓣比            = {leak_db:.1f} dB")
EIRP_side_dBW = EIRP_DBW - leak_db
print(f"    地面方向等效 EIRP    = {EIRP_side_dBW:.1f} dBW = {dbw2dbm(EIRP_side_dBW):.1f} dBm")

print(f"\n[2] 接收端噪声底")
print(f"    T_sys = {T_SYS:.1f} K  (T_ant={T_ANT_K}K, NF={NF_DB}dB)")
# N = kTB
k = 1.380649e-23
N_dBW = 10*math.log10(k * T_SYS * BW_HZ)
print(f"    N = kTB = {N_dBW:.1f} dBW = {dbw2dbm(N_dBW):.1f} dBm  (BW={BW_HZ/1e6:.0f} MHz)")

print(f"\n[3] 不同距离下的接收电平与 SNR")
print(f"    {'R(km)':>8} {'FSPL(dB)':>10} {'Pr(dBm)':>12} {'SNR(dB)':>10}")
rows = []
for r_km in [0.5, 1, 2, 5, 10, 20, 50, 100, 500, 1000]:
    pl = fspl_db(r_km, F_GHz)
    # Pr = EIRP_side + G_rx - FSPL  （EIRP 已含发射增益；G_rx 为接收增益）
    Pr_dBW = EIRP_side_dBW + G_RX_DBI - pl
    Pr_dBm = dbw2dbm(Pr_dBW)
    snr = Pr_dBW - N_dBW
    rows.append((r_km, pl, Pr_dBm, snr))
    print(f"    {r_km:>8} {pl:>10.1f} {Pr_dBm:>12.1f} {snr:>10.1f}")

print(f"\n[4] 探测灵敏度边界（SNR = 0 dB 时的最大距离）")
# 解：EIRP_side + G_rx - (20log10(d)+20log10(f)+92.45) = N_dBW
# d_km = 10 ** ((EIRP_side+G_rx-N_dBW-20log10(f)-92.45)/20)
exp = (EIRP_side_dBW + G_RX_DBI - N_dBW - 20*math.log10(F_GHz) - 92.45)/20
d_max = 10**exp
print(f"    d_max(SNR=0dB) = {d_max:.1f} km")
exp10 = (EIRP_side_dBW + G_RX_DBI - N_dBW - 10 - 20*math.log10(F_GHz) - 92.45)/20
print(f"    d_max(SNR=10dB 可解调) = {10**exp10:.1f} km")

print(f"\n[5] 若改用窄带检测（只占 1 MHz 子载波，带宽换取灵敏度）")
for bw in [240e6, 20e6, 1e6, 100e3]:
    N_bw = 10*math.log10(k*T_SYS*bw)
    exp_bw = (EIRP_side_dBW + G_RX_DBI - (N_bw+10) - 20*math.log10(F_GHz) - 92.45)/20
    print(f"    BW={bw/1e6:>7.2f} MHz  N={dbw2dbm(N_bw):>7.1f} dBm  d_max(SNR=10dB)={10**exp_bw:.1f} km")

print(f"\n[6] 关键结论")
print(f"    · 主/旁瓣差 {leak_db:.0f} dB 是全部难度来源：终端并非'不泄漏'，而是泄漏被压低了 {leak_db:.0f} dB")
print(f"    · 240 MHz 全带宽内 SNR=0 的探测半径约 {d_max:.0f} km —— 城区组网可行")
print(f"    · 同参数换成 100 kHz 窄带检测，探测半径可延长到 {10**((EIRP_side_dBW+G_RX_DBI-10*math.log10(k*T_SYS*100e3)-10-20*math.log10(F_GHz)-92.45)/20):.0f} km")
print(f"    · 但窄带检测要求先知道信号在哪个子载波——回到'指纹库'问题，不能白拿这 {10*math.log10(240e6/100e3):.0f} dB")
