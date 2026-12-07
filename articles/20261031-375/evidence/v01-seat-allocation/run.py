#!/usr/bin/env python3
"""
v01-seat-allocation: 同一组选票，两套选举公式
- 场景：60 个单名选区 / 100 个议会席位，五党
- 公式1: FPTP（赢者通吃，每选区 1 席）
- 公式2: 名单比例代表（largest remainder, Hare quota），分别带/不带 5% 门槛
- 指标：各党席位、浪费票率、有效政党数（Laakso-Taagepera）
固定随机种子，可复现。
"""
import random, math

SEED = 42
N_DISTRICTS = 60
N_SEATS_PR = 100
THRESHOLD = 0.05

# 全国真实偏好分布（模拟"民意"）：A 41% / B 34% / C 14% / D 8% / E 3%
TRUE_SHARES = {"A党": 0.41, "B党": 0.34, "C党": 0.14, "D党": 0.08, "E党": 0.03}

rng = random.Random(SEED)

# 生成 60 个选区的投票：全国偏好 + 选区级扰动（固定种子）
districts = []
for d in range(N_DISTRICTS):
    # 对份额做 Dirichlet 式扰动（用高斯扰动后归一）
    w = {p: max(0.001, s * (1 + rng.gauss(0, 0.18))) for p, s in TRUE_SHARES.items()}
    tot = sum(w.values())
    v = {p: w[p] / tot for p in w}
    districts.append(v)

parties = list(TRUE_SHARES.keys())

# ---------- 公式 1: FPTP ----------
fptp_seats = {p: 0 for p in parties}
fptp_district_winners = []
for v in districts:
    winner = max(v, key=v.get)
    fptp_seats[winner] += 1
    fptp_district_winners.append((winner, v[winner]))

total_votes_sim = sum(1 for _ in districts)  # 归一化权重即可

# FPTP 浪费票率 = 1 - 胜选者得票 - （落选者全部浪费）
wasted_fptp = 0.0
for v in districts:
    w = max(v.values())
    wasted_fptp += 1 - w  # 该选区未投给胜者的票全部浪费
wasted_fptp_rate = wasted_fptp / N_DISTRICTS

# ---------- 公式 2: 比例代表（largest remainder, Hare quota） ----------
def pr_allocation(shares, n_seats, threshold=None):
    eligible = {p: s for p, s in shares.items() if threshold is None or s >= threshold}
    below = {p: s for p, s in shares.items() if p not in eligible}
    tot_eligible = sum(eligible.values())
    norm = {p: s / tot_eligible for p, s in eligible.items()}  # 重归一（门槛淘汰后）
    quotas = {p: norm[p] * n_seats for p in eligible}
    seats = {p: int(math.floor(q)) for p, q in quotas.items()}
    remain = n_seats - sum(seats.values())
    by_remainder = sorted(eligible, key=lambda p: (quotas[p] - seats[p]), reverse=True)
    for p in by_remainder[:remain]:
        seats[p] += 1
    for p in below:
        seats[p] = 0
    return seats, below

national_shares = {p: sum(v[p] for v in districts) / N_DISTRICTS for p in parties}

pr_seats, _ = pr_allocation(national_shares, N_SEATS_PR)
pr_seats_t, below_t = pr_allocation(national_shares, N_SEATS_PR, threshold=THRESHOLD)

# PR 浪费票率（门槛版：未过门槛的票全浪费 + 余数浪费≈0，按 Hare 口径忽略小数余票）
wasted_pr_t = sum(national_shares[p] for p in below_t)

# ---------- 有效政党数 ----------
def effective_n(shares_or_seats):
    s = sum(shares_or_seats.values())
    return 1.0 / sum((x / s) ** 2 for x in shares_or_seats.values() if x > 0)

nv_votes = effective_n(national_shares)
nv_fptp = effective_n(fptp_seats)
nv_pr = effective_n(pr_seats_t)

# ---------- 输出 ----------
print("=" * 72)
print("v01-seat-allocation | 同一组选票 × 两套公式 | seed=42")
print("=" * 72)
print(f"模拟设置: {N_DISTRICTS} 个选区(FPTP) / {N_SEATS_PR} 席(PR), 门槛={THRESHOLD:.0%}")
print("\n[1] 全国得票率（60 选区平均，含选区扰动）:")
for p in parties:
    print(f"    {p}: {national_shares[p]*100:.1f}%")

print("\n[2] 公式1 FPTP（赢者通吃，60 席）:")
for p in parties:
    share_of_seats = fptp_seats[p] / N_DISTRICTS
    print(f"    {p}: 得票 {national_shares[p]*100:5.1f}% -> 席位 {fptp_seats[p]:2d} ({share_of_seats*100:5.1f}%)")
print(f"    浪费票率(未投给各选区胜者的票): {wasted_fptp_rate*100:.1f}%")

print(f"\n[3] 公式2 PR（largest remainder, 100 席, 无门槛）:")
for p in parties:
    print(f"    {p}: 得票 {national_shares[p]*100:5.1f}% -> 席位 {pr_seats[p]:3d} ({pr_seats[p]}%)")

print(f"\n[4] 公式2 PR + 5% 门槛（100 席）:")
for p in parties:
    tag = " <- 被门槛拦下" if p in below_t else ""
    print(f"    {p}: 得票 {national_shares[p]*100:5.1f}% -> 席位 {pr_seats_t[p]:3d} ({pr_seats_t[p]}%){tag}")
print(f"    门槛直接浪费的票: {wasted_pr_t*100:.1f}%")

print("\n[5] 有效政党数 Laakso-Taagepera:")
print(f"    选票层面 Nv: {nv_votes:.2f}")
print(f"    FPTP 席位层面 Nv: {nv_fptp:.2f}")
print(f"    PR+5% 席位层面 Nv: {nv_pr:.2f}")

print("\n[6] 关键对比:")
top2_fptp = sum(sorted(fptp_seats.values(), reverse=True)[:2]) / N_DISTRICTS
top2_pr = sum(sorted(pr_seats_t.values(), reverse=True)[:2]) / N_SEATS_PR
print(f"    前两大党席位占比: FPTP {top2_fptp*100:.1f}% vs PR+门槛 {top2_pr*100:.1f}%")
print(f"    席位集中度(领先党-第二大党差): FPTP {max(fptp_seats.values())-sorted(fptp_seats.values(),reverse=True)[1]} 席 vs PR {max(pr_seats_t.values())-sorted(pr_seats_t.values(),reverse=True)[1]} 席")
