"""规范化分类标签（裁掉名字后缀、剔除幻觉标签）并出干净报告"""
import json, re
from collections import Counter

DIR = r"c:\Users\haito\python code\LLM_Hospice_care"
VALID = {f"T{t}_{s}" for t,n in {1:6,2:4,3:3,4:3,5:5,6:1}.items() for s in range(1,n+1)}
NAMES = {
 "T1_1":"自主","T1_2":"尊严","T1_3":"病情告知","T1_4":"双重效应","T1_5":"公平","T1_6":"忠诚",
 "T2_1":"临床照护决策","T2_2":"保密","T2_3":"照护目标","T2_4":"心理能力",
 "T3_1":"家庭决策者","T3_2":"遗传","T3_3":"陪护隐私",
 "T4_1":"机构政策冲突","T4_2":"机构资源","T4_3":"团队内部冲突",
 "T5_1":"协助死亡","T5_2":"法律冲突","T5_3":"专科可及性","T5_4":"文化灵性","T5_5":"自杀","T6_1":"姑息哲学"}

def norm(lbl):
    m = re.match(r"(T\d_\d)", lbl.strip())
    return m.group(1) if m else None

data = json.load(open(rf"{DIR}\dilemma_classified.json", encoding="utf-8"))
dil = [r for r in data if r.get("is_dilemma")]
n, nd = len(data), len(dil)

# 规范化标签写回
bad = Counter()
for r in dil:
    clean = []
    for l in r.get("schofield_labels", []):
        nl = norm(l)
        if nl in VALID: clean.append(nl)
        elif nl: bad[nl]+=1
    r["schofield_labels"] = sorted(set(clean))
json.dump(data, open(rf"{DIR}\dilemma_classified.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)

lab = Counter(l for r in dil for l in r["schofield_labels"])
theme = Counter(l[:2] for r in dil for l in r["schofield_labels"])
nun = sum(1 for r in dil if r.get("unmappable"))

print(f"总分类 {n} | 真困境 {nd} ({nd/n*100:.0f}%)")
print(f"类型: {dict(Counter(r.get('post_type') for r in data))}")
print(f"剔除的幻觉标签: {dict(bad)}\n")
print("Theme 层:")
for t in ["T1","T2","T3","T4","T5","T6"]:
    print(f"  {t}: {theme.get(t,0)}")
print("\nSubtheme（规范化后，% of 1643困境）:")
for k,c in lab.most_common():
    print(f"  {k} {NAMES[k]:8} {c:5}  ({c/nd*100:.0f}%)")
print(f"\n归不进Schofield: {nun}/{nd} ({nun/nd*100:.1f}%)")
empty = [f"{k}{NAMES[k]}" for k in VALID if lab.get(k,0)==0]
print(f"零样本子主题: {empty}")
