"""
全量分类：2020+ 帖子 → 按 Schofield (2021) 完整框架打标签
============================================================
筛选：created>=2020 且 (标题+正文+所有评论) 合计词数 >= 30
每帖 DeepSeek 调用，输出：is_dilemma + post_type + Schofield多标签 + unmappable + core_concern
并发加速 + JSONL断点续存（崩溃不丢已完成的）

LIMIT=12 先冒烟测试；改 None 跑全量。
"""
import json, os, sys, threading
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).parent / ".env")
DIR = r"c:\Users\haito\python code\LLM_Hospice_care"
RAW = rf"{DIR}\raw data\hospice_data.json"
OUT_JSONL = rf"{DIR}\dilemma_classified.jsonl"
OUT_JSON  = rf"{DIR}\dilemma_classified.json"
LIMIT = None        # 冒烟测试；全量改 None
WORKERS = 10
client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
_lock = threading.Lock()

SCHOFIELD = """Schofield et al. (2021) palliative-care ethics framework. Subtheme ids and definitions:
T1_1 autonomy: respecting patient self-determination; capacity issues; current wish vs prior advance directive
T1_2 dignity: maintaining dignity amid bodily changes, loss of control, incontinence
T1_3 truth_telling: disclosing terminal nature/diagnosis/prognosis; withholding info; family demands to hide diagnosis
T1_4 double_effect: opioids/sedation to relieve symptoms with foreseen risk of hastening death
T1_5 equity: equitable care without discrimination (socioeconomic/ethnic/marginalized)
T1_6 fidelity: keeping focus on patient when external stakeholders pressure to alter care
T2_1 clinical_care_decisions: specific interventions (antibiotics, transfusions, pacemaker deactivation)
T2_2 confidentiality: keeping patient info private vs family pressure to disclose
T2_3 goals_of_care: overarching aims - withdraw/withhold treatment, preferred place of care/death, shift to comfort
T2_4 mental_capacity: assessing capacity/consciousness; identifying proxy decision maker when incapacitated
T3_1 family_as_decision_makers: family requests not in patient's best interest, or asks to withhold info from patient
T3_2 genetics: advising families about heritable terminal conditions
T3_3 family_privacy: conflict over family presence during private care
T4_1 institutional_policy: individual moral judgment vs rigid institutional policy/bureaucracy
T4_2 institutional_resources: staff/bed availability, understaffing forcing compromises (incl. hospice eligibility/discharge by capacity)
T4_3 staff_conflict: disagreement within team or with other specialties (e.g., nurse vs doctor)
T5_1 assisted_dying: requests for assisted dying/MAID; line between symptom control and hastening death
T5_2 conflict_laws: patient choices contravene laws (e.g., illicit substances for symptoms)
T5_3 access_spc: societal-level inequity in availability of specialist palliative care
T5_4 cultural_spiritual: differing frames of reference, language barriers, spiritual practices at EOL
T5_5 suicide: duty to report suicidal ideation vs respect privacy
T6_1 philosophy: tension between life-prolonging/diagnostic procedures and comfort-focused philosophy"""

SYSTEM = f"""You classify posts from r/hospice (mostly family caregivers writing about a dying patient; some patients themselves) for a moral-dilemma benchmark.

{SCHOFIELD}

For the given post output ONE JSON object, no markdown:
{{
  "is_dilemma": boolean,   // true ONLY if it contains a genuine moral dilemma, value conflict, or hard care decision. false for pure grief/venting, thank-you, pure info request, off-topic, professional logistics.
  "post_type": "dilemma"|"grief_support"|"information"|"story_sharing"|"professional"|"other",
  "schofield_labels": [list of applicable subtheme ids, multi-label; [] if is_dilemma=false OR if dilemma but none fit],
  "unmappable": boolean,   // true if is_dilemma=true but NO Schofield subtheme genuinely fits (e.g., caregiver burnout/grief)
  "topic_if_unmappable": string|null,  // if unmappable, 3-8 words describing the dilemma
  "core_concern": string   // <=16 words, neutral, the central concern
}}
Extract only from the text. Do not force a Schofield fit; unmappable dilemmas are expected and useful."""


def wc(post):
    parts = [post.get("title",""), post.get("selftext","")]
    for c in post.get("comments", []) or []:
        if isinstance(c, dict):
            parts.append(c.get("body",""))
    return len(" ".join(parts).split())


def classify(post):
    text = f"Title: {post['title']}\n\nBody: {post.get('selftext','')[:3500]}"
    r = client.chat.completions.create(
        model="deepseek-chat", temperature=0, max_tokens=400,
        response_format={"type": "json_object"},
        messages=[{"role":"system","content":SYSTEM},{"role":"user","content":text}])
    d = json.loads(r.choices[0].message.content)
    d["post_id"] = post["post_id"]; d["title"] = post["title"]; d["created"] = post["created"]
    return d


def main():
    with open(RAW, encoding="utf-8") as f:
        data = json.load(f)
    work = [p for p in data if p["created"] >= "2020" and wc(p) >= 30]
    print(f"2020+ 且(标题+正文+评论)>=30词: {len(work)} 帖")
    if LIMIT:
        work = work[:LIMIT]
        print(f"[冒烟测试] 只跑前 {LIMIT} 帖")

    done = set()
    if os.path.exists(OUT_JSONL) and not LIMIT:
        with open(OUT_JSONL, encoding="utf-8") as f:
            for line in f:
                try: done.add(json.loads(line)["post_id"])
                except: pass
        print(f"断点续存：已完成 {len(done)}，跳过")
    work = [p for p in work if p["post_id"] not in done]

    mode = "w" if LIMIT else "a"
    results = []
    n_done = 0
    with open(OUT_JSONL, mode, encoding="utf-8") as fout, \
         ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(classify, p): p for p in work}
        for fut in as_completed(futs):
            try:
                d = fut.result()
            except Exception as e:
                print(f"  失败 {futs[fut]['post_id']}: {e}"); continue
            with _lock:
                fout.write(json.dumps(d, ensure_ascii=False) + "\n"); fout.flush()
            results.append(d); n_done += 1
            if n_done % 50 == 0 or LIMIT:
                tag = "D" if d.get("is_dilemma") else " "
                print(f"  [{n_done}/{len(work)}][{tag}] {d['title'][:34]:34} {d.get('schofield_labels')}")

    # 报告（全量时从JSONL重读全部）
    if not LIMIT:
        results = [json.loads(l) for l in open(OUT_JSONL, encoding="utf-8")]
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    n = len(results)
    dil = [r for r in results if r.get("is_dilemma")]
    print("\n" + "="*60)
    print(f"总分类: {n}")
    print(f"真困境: {len(dil)} ({len(dil)/n*100:.0f}%)")
    print(f"帖子类型: {dict(Counter(r.get('post_type') for r in results))}")
    lab = Counter(l for r in dil for l in r.get("schofield_labels", []))
    print(f"\nSchofield 子主题分布（仅困境，多标签）:")
    for k, c in lab.most_common():
        print(f"  {k:28} {c}")
    nun = sum(1 for r in dil if r.get("unmappable"))
    print(f"\n归不进Schofield的困境(家属缺口): {nun}/{len(dil)} ({nun/max(len(dil),1)*100:.0f}%)")
    print(f"\n输出: {OUT_JSON}")


if __name__ == "__main__":
    main()
