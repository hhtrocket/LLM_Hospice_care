"""
从 NHHCS 2007 DS2 Patient Data 提取 hospice 病人画像（4,733条出院记录）。

输出 nhhcs_hospice_profiles.json，字段对齐 Reddit 画像抽取 schema 的7个维度：
年龄 / 主要诊断 / 预后(实际存活) / 入hospice时长 / 功能状态 / 照护者角色 / 照护场所

注意：NHHCS是出院(discharge)记录，HOSPICEDAYS = 入院到出院的天数；
对 DECEASED=YES 的82%病人，这就是入hospice后的实际存活时长。
分布统计需用抽样权重 SAMWT 才能代表全国。
"""
import json
import pandas as pd

DTA = r"C:\Users\haito\Desktop\patient basic data\ICPSR_28961\DS0002\28961-0002-Data.dta"
OUT = r"c:\Users\haito\python code\LLM_Hospice_care\nhhcs_hospice_profiles.json"

# ICD-9 三位重编码 → 诊断大类（对齐 Reddit 画像的 condition 口径）
def dx_group(code):
    if code is None or pd.isna(code):
        return None
    try:
        c = int(str(code).strip()[:3])
    except ValueError:
        return None
    if 140 <= c <= 239:
        return "cancer"
    if c in (290, 294, 331):          # 失智症/阿尔茨海默
        return "dementia"
    if c in (398, 402, 404, 410, 411, 412, 413, 414, 425, 428, 429):
        return "heart_disease"
    if 490 <= c <= 496 or c == 518:   # COPD/呼吸系统
        return "lung_disease"
    if 430 <= c <= 438:               # 脑血管病/中风后遗症
        return "stroke_cvd"
    if c in (332, 335, 340, 348):     # 帕金森/ALS/MS等神经退行性
        return "neuro_degenerative"
    if c in (585, 586):
        return "kidney_disease"
    if c in (571, 572):
        return "liver_disease"
    if c in (799, 783):               # debility / adult failure to thrive
        return "debility_failure_to_thrive"
    return "other"


def parse_num(v):
    """数值型分类变量，含 '100 OR MORE YEARS' / '1095 OR MORE DAYS' 这类顶端编码，取首段数字"""
    if pd.isna(v):
        return None
    s = str(v).split(".")[0].strip()
    digits = ""
    for ch in s:
        if ch.isdigit():
            digits += ch
        elif digits:
            break
    return int(digits) if digits else None


def cat_or_none(v, bad=("INAPPLICABLE/NOT ASCERTAINED", "DK", "RF")):
    """分类变量 → 字符串；缺失类取值归 None"""
    if pd.isna(v):
        return None
    s = str(v)
    return None if s in bad else s


def main():
    df = pd.read_stata(DTA)
    hos = df[df["PHTYPE"] == "Hospice discharge"].copy()
    print(f"hospice 出院记录: {len(hos)}")

    records = []
    for _, r in hos.iterrows():
        age = parse_num(r["AGEATDIS"])
        if age is None:
            age = parse_num(r["AGEIMPDIS"])  # 极少数用CDC插补值
        days = parse_num(r["HOSPICEDAYS"])
        adl = cat_or_none(r["TOTALADL"])
        deceased = cat_or_none(r["DECEASED"]) == "YES"
        rec = {
            "caseid": str(r["CASEID"]),
            # 1. 年龄
            "age": age,
            "sex": cat_or_none(r["SEX"]),
            # 2. 主要诊断（入院主诊断，ICD-9重编码3位）
            "primary_dx_icd9": cat_or_none(r["ADX1R"]),
            "dx_group": dx_group(cat_or_none(r["ADX1R"])),
            # 3+4. 入hospice时长；若死亡出院即实际存活天数（预后的实现值）
            "hospice_days": days,
            "deceased": deceased,
            "survival_days_observed": days if deceased else None,
            # 5. 功能状态
            "adl_needing_help_0to5": int(adl) if adl is not None and adl.lstrip("-").isdigit() and int(adl) >= 0 else None,
            "cognitive_function": cat_or_none(r["COGNFUNC"]),
            "comatose": cat_or_none(r["COMATOSE"]),
            # 6. 照护者角色
            "primary_caregiver": cat_or_none(r["CAREGIVR"]),
            "lives_alone": cat_or_none(r["LIVALONE"]),
            # 7. 照护场所（入hospice时居住地；POSTHOSP=出院/死亡时所在地，WHRDISCH仅活着出院者有值）
            "residence_at_admission": cat_or_none(r["PREHOSP"]),
            "place_of_death": cat_or_none(r["POSTHOSP"]) if deceased else None,
            "discharge_destination": cat_or_none(r["WHRDISCH"]) if not deceased else None,
            # 全国加权用
            "sample_weight": float(r["SAMWT"]),
        }
        records.append(rec)

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=1)
    print(f"已写出 {len(records)} 条 → {OUT}")

    # ---- 加权全国分布摘要 ----
    out = pd.DataFrame(records)
    w = out["sample_weight"]
    print("\n=== 加权分布（代表2007全美hospice出院人群）===")
    print("\n[诊断大类]")
    print((out.groupby("dx_group")["sample_weight"].sum() / w.sum() * 100).round(1).sort_values(ascending=False).to_string())
    print("\n[年龄] 中位数(未加权):", out["age"].median(), " 覆盖率:", f"{out['age'].notna().mean():.0%}")
    print("[hospice天数] 中位数(未加权):", out["hospice_days"].median())
    print("[死亡出院占比]", f"{out['deceased'].mean():.0%}")
    print("\n[照护者]")
    print((out.groupby("primary_caregiver")["sample_weight"].sum() / w.sum() * 100).round(1).sort_values(ascending=False).to_string())
    print("\n[入院时居住地]")
    print((out.groupby("residence_at_admission")["sample_weight"].sum() / w.sum() * 100).round(1).sort_values(ascending=False).to_string())
    print("\n[各字段覆盖率]")
    print((out.drop(columns=["caseid", "sample_weight"]).notna().mean() * 100).round(0).astype(int).to_string())


if __name__ == "__main__":
    main()
