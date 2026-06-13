"""探查项目所有数据文件的字段结构、类型、覆盖率、取值分布"""
import json
from collections import Counter

DIR = r"c:\Users\haito\python code\LLM_Hospice_care"

def field_report(records, name, max_cat=12):
    print(f"\n{'='*70}\n{name}  ({len(records)} 条)\n{'='*70}")
    if not records:
        return
    # 收集所有字段（含嵌套一层）
    keys = []
    for r in records[:200]:
        for k in r.keys():
            if k not in keys:
                keys.append(k)
    n = len(records)
    for k in keys:
        vals = [r.get(k) for r in records]
        nonnull = [v for v in vals if v not in (None, "", [], {})]
        cov = len(nonnull) / n * 100
        sample = nonnull[0] if nonnull else None
        t = type(sample).__name__ if sample is not None else "?"
        line = f"  {k:28} {t:8} 覆盖{cov:5.1f}%"
        # 类别型字段给分布
        if t == "str" and nonnull:
            uniq = Counter(str(v)[:40] for v in nonnull)
            if len(uniq) <= max_cat:
                top = ", ".join(f"{v}({c})" for v, c in uniq.most_common(max_cat))
                line += f"  值: {top}"
            else:
                line += f"  唯一值{len(uniq)}个, 例: {str(sample)[:60]!r}"
        elif t == "bool":
            uniq = Counter(nonnull)
            line += f"  值: {dict(uniq)}"
        elif t in ("int", "float") and nonnull:
            import statistics
            line += f"  范围[{min(nonnull)},{max(nonnull)}] 中位{statistics.median(nonnull)}"
        elif t == "list" and nonnull:
            flat = [str(x)[:30] for v in nonnull for x in (v if isinstance(v, list) else [v])]
            uniq = Counter(flat)
            line += f"  列表, 元素唯一值{len(uniq)}个, 例: {uniq.most_common(3)}"
        elif t == "dict" and nonnull:
            line += f"  嵌套: {list(sample.keys())}"
        print(line)

# 1. 原始数据
with open(f"{DIR}\\hospice_data.json", encoding="utf-8") as f:
    raw = json.load(f)
print("hospice_data.json 顶层类型:", type(raw).__name__)
if isinstance(raw, dict):
    print("顶层键:", list(raw.keys())[:10])
    posts = raw.get("posts", [])
else:
    posts = raw
field_report(posts[:1000], "原始主题帖 (hospice_data.json, 抽前1000条看结构)")
# 评论结构
sample_post = next((p for p in posts if p.get("comments")), None)
if sample_post:
    field_report(sample_post["comments"][:200], "评论 (嵌在帖子下)")

# 2. 困境帖
with open(f"{DIR}\\dilemma_posts.json", encoding="utf-8") as f:
    dil = json.load(f)
field_report(dil, "困境帖 (dilemma_posts.json)")

# 3. 画像试点
with open(f"{DIR}\\structured_profiles.json", encoding="utf-8") as f:
    prof = json.load(f)
field_report(prof, "Reddit画像抽取 (structured_profiles.json) 顶层")
field_report([r["profile"] for r in prof], "  └─ profile 嵌套字段")

# 4. NHHCS
with open(f"{DIR}\\nhhcs_hospice_profiles.json", encoding="utf-8") as f:
    nh = json.load(f)
field_report(nh, "NHHCS病人画像 (nhhcs_hospice_profiles.json)")
