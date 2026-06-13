"""
解析 Academic Torrents 下载的 Pushshift Reddit 数据
输入：hospice_submissions.zst + hospice_comments.zst
输出：hospice_data.json（与 reddit_hospice_collect.py 格式一致）
"""

import zstandard
import json
import os
from datetime import datetime, timezone
from collections import defaultdict

SUBMISSIONS_FILE = r"C:\Users\haito\Desktop\subreddits24\hospice_submissions.zst"
COMMENTS_FILE    = r"C:\Users\haito\Desktop\subreddits24\hospice_comments.zst"
OUTPUT_DIR       = r"C:\Users\haito\python code\LLM_Hospice_care"
OUTPUT_FILE      = os.path.join(OUTPUT_DIR, "hospice_data.json")

os.makedirs(OUTPUT_DIR, exist_ok=True)


def ts(utc_val):
    try:
        return datetime.fromtimestamp(int(utc_val), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return str(utc_val)


def read_zst(filepath):
    """逐行读取 zst 压缩的 NDJSON 文件"""
    dctx = zstandard.ZstdDecompressor(max_window_size=2**31)
    with open(filepath, "rb") as fh:
        with dctx.stream_reader(fh) as reader:
            buffer = b""
            while True:
                chunk = reader.read(2**20)  # 每次读 1MB
                if not chunk:
                    break
                buffer += chunk
                lines = buffer.split(b"\n")
                buffer = lines[-1]  # 最后一行可能不完整，留到下次
                for line in lines[:-1]:
                    line = line.strip()
                    if line:
                        try:
                            yield json.loads(line)
                        except json.JSONDecodeError:
                            continue
            # 处理末尾剩余
            if buffer.strip():
                try:
                    yield json.loads(buffer)
                except json.JSONDecodeError:
                    pass


def main():
    # ── 第一步：读取所有主题帖 ──
    print("正在读取 submissions...")
    submissions = {}
    for i, obj in enumerate(read_zst(SUBMISSIONS_FILE)):
        post_id = obj.get("id", "")
        submissions[post_id] = {
            "post_id":      post_id,
            "title":        obj.get("title", ""),
            "selftext":     obj.get("selftext", "") or "",
            "author":       obj.get("author", "[deleted]"),
            "score":        obj.get("score", 0),
            "upvote_ratio": obj.get("upvote_ratio", None),
            "num_comments": obj.get("num_comments", 0),
            "flair":        obj.get("link_flair_text", None),
            "created":      ts(obj.get("created_utc", 0)),
            "permalink":    "https://www.reddit.com" + obj.get("permalink", ""),
            "comments":     [],
        }
        if (i + 1) % 500 == 0:
            print(f"  已读 {i+1} 个主题帖...")

    print(f"主题帖总计：{len(submissions)} 个\n")

    # ── 第二步：读取评论，按帖子归组 ──
    print("正在读取 comments...")
    comments_by_post = defaultdict(list)
    for i, obj in enumerate(read_zst(COMMENTS_FILE)):
        link_id = obj.get("link_id", "")          # 格式 "t3_xxxxxx"
        post_id = link_id.replace("t3_", "") if link_id.startswith("t3_") else link_id
        comments_by_post[post_id].append({
            "comment_id": obj.get("id", ""),
            "parent_id":  obj.get("parent_id", ""),
            "body":       obj.get("body", ""),
            "author":     obj.get("author", "[deleted]"),
            "score":      obj.get("score", 0),
            "created":    ts(obj.get("created_utc", 0)),
            "is_op":      obj.get("is_submitter", False),
        })
        if (i + 1) % 5000 == 0:
            print(f"  已读 {i+1} 条评论...")

    total_comments = sum(len(v) for v in comments_by_post.values())
    print(f"评论总计：{total_comments} 条\n")

    # ── 第三步：合并 ──
    results = []
    for post_id, post in submissions.items():
        post["comments"] = comments_by_post.get(post_id, [])
        results.append(post)

    # 按时间排序（新→旧）
    results.sort(key=lambda x: x["created"], reverse=True)

    # ── 第四步：保存 ──
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"完成！共 {len(results)} 个帖子，{total_comments} 条评论")
    print(f"已保存到 {OUTPUT_FILE}")

    # 打印前3条预览
    print("\n── 数据预览（前3帖）──")
    for p in results[:3]:
        print(f"  [{p['created']}] {p['title'][:60]}")
        print(f"    评论数: {len(p['comments'])}  score: {p['score']}")


if __name__ == "__main__":
    main()