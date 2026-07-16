"""微信公众号文章 AI 写作特工队 — MVP 命令行入口
Version: 0.3.0  |  更新: 2026-06-11  |  @see CHANGELOG.md

用法：
    python main.py "AI如何改变职场"              # 单篇文章
    python main.py --file topics.txt              # 文件批量（一行一个主题）
    python main.py --count 20                     # 同主题生成20篇不同角度
    python main.py --count 20 --parallel 5        # 5篇并发，加速
     python main.py "热点话题"                         # 仅微信版（默认）
     python main.py "热点话题" --platforms zhihu,toutiao,xueqiu  # 多平台同步
"""

import sys
import os
import re
import argparse
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── 环境配置 ──
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("DEEPSEEK_API_KEY", "")

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "_cache")

from crew import kickoff


def safe_print(text: str):
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", errors="replace").decode("ascii"))


def extract_html_from_result(result_str: str) -> str:
    """从 Publisher 输出中提取纯 HTML 正文"""
    # 1: 闭合的 code block
    match = re.search(r"```html\n([\s\S]*?)```", result_str)
    if match:
        return _extract_section(match.group(1).strip())
    # 2: 未闭合 — 从 ```html 到 </section>
    match = re.search(r"```html\n([\s\S]*?</section>)", result_str)
    if match:
        return _extract_section(match.group(1).strip())
    # 3: 未闭合且无 </section> — 到下一个 ## 或 ---
    match = re.search(r"```html\n([\s\S]*?)(?=\n##\s|\n---\s|\Z)", result_str)
    if match:
        return _extract_section(match.group(1).strip())
    # 4: 纯 HTML section
    match = re.search(r"(<section[\s\S]*?</section>)", result_str)
    if match:
        return match.group(1).strip()
    return ""


def _extract_section(html_block: str) -> str:
    """从 HTML 块中提取 section，若未闭合自动补全"""
    # 1: 找最后一个 </section>，取最长匹配
    matches = [(m.start(), m.group(1)) for m in re.finditer(r"(<section[\s\S]*?</section>)", html_block)]
    if matches:
        result = matches[-1][1].strip()
        if len(result) > 800:
            return result
    # 2: 无完整 section 或太短 → 取全部内容并包裹
    sec = re.search(r"(<section[\s\S]*)", html_block)
    if sec:
        bare = sec.group(1).strip()
        if "</section>" not in bare[-50:]:
            bare += "\n</section>"
        return bare
    # 3: 完全没有 <section> 标签 → 手动包裹
    return f"<section>{html_block}</section>"


def save_file(content: str, filename: str) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    filepath = os.path.join(CACHE_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath


def save_file_to(content: str, filename: str, directory: str) -> str:
    os.makedirs(directory, exist_ok=True)
    filepath = os.path.join(directory, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath


def process_charts(result_str: str, output_dir: str) -> tuple:
    """扫描文章中的 [chart:...] 标记并生成图表
    返回 (chart_files: list, marker_to_file: dict)"""
    from tools import ChartTool

    chart_pattern = re.compile(r"\[chart:(bar|line|pie)\|([^]]+)\]")
    matches = list(dict.fromkeys(chart_pattern.findall(result_str)).keys())  # 去重
    chart_files = []
    marker_to_file = {}

    for i, (ctype, data) in enumerate(matches, 1):
        title = f"chart_{i}"
        if "|" in data:
            data, title = data.rsplit("|", 1)
        instruction = f"{ctype}|{data}|{title}"
        result = ChartTool.generate_chart(instruction, output_dir)
        if result.startswith("[ChartTool] Chart saved:"):
            path = result.replace("[ChartTool] Chart saved: ", "").strip()
            chart_files.append(path)
            marker_text = f"[chart:{ctype}|{data}|{title}]"
            marker_to_file[marker_text] = path
            safe_print(f"  Chart #{i}: {title} -> {os.path.basename(path)}")

    return chart_files, marker_to_file


def embed_charts_in_html(html_content: str, marker_to_file: dict) -> str:
    """将 HTML 中的 [chart:...] 标记替换为 base64 内嵌图片"""
    import base64
    import re as _re

    def _replace(match):
        marker = match.group(0)
        # 尝试精确匹配
        path = marker_to_file.get(marker)
        if not path:
            # 回退：按类型+数据部分模糊匹配
            for mk, fp in marker_to_file.items():
                if mk.startswith(marker[: marker.rfind("]") + 1]) or marker.startswith(mk[: mk.rfind("]") + 1]):
                    path = fp
                    break
        if path:
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return f'<img src="data:image/png;base64,{b64}" alt="{os.path.basename(path)}" style="max-width:100%">'
        return marker  # 没找到对应文件，保留原文

    return _re.sub(r"\[chart:[^\]]+\]", _replace, html_content)


def extract_platform_outputs(result_str: str) -> dict:
    """从 CrewAI 终态输出中提取多平台版本。返回 {平台名: 内容}"""
    outputs = {}
    for plat in ("zhihu", "toutiao", "xueqiu"):
        start_tag = f"### PLATFORM: {plat}"
        idx = result_str.find(start_tag)
        if idx == -1:
            continue
        start = idx + len(start_tag)
        content_start = result_str.index("\n", start) + 1 if "\n" in result_str[start:] else start
        end = len(result_str)
        for next_plat in ("zhihu", "toutiao", "xueqiu"):
            next_tag = f"\n### PLATFORM: {next_plat}"
            next_idx = result_str.find(next_tag, start)
            if next_idx != -1 and next_idx < end:
                end = next_idx
        content = result_str[content_start:end].strip()
        if len(content) > 200:
            outputs[plat] = content
    return outputs


def extract_title_from_result(result_str: str) -> str:
    """从 CrewAI 输出中提取文章标题（优先从 HTML h2 提取）"""
    # 方式1：从已提取的 HTML 中找第一个 h2（Publisher 固定格式）
    html = extract_html_from_result(result_str)
    if html:
        m = re.search(r"<h2[^>]*>([^<]+)</h2>", html)
        if m:
            title = m.group(1).strip()
            # 清理编号前缀如 "01 " "一、"
            title = re.sub(r'^\d+\s+', '', title)
            title = re.sub(r'^[一二三四五六七八九十]+[、．.\s]+', '', title)
            if 5 < len(title) < 50:
                return title
    # 方式2：回退搜「推荐选用：标题X」格式
    m = re.search(r"推荐选用[：:]\s*标题\s*([1-3])", result_str)
    if m:
        chosen = m.group(1)
        mark_pat = rf"\*\*标题\s*{chosen}[^\n]*\*\*\s*\n"
        mm = re.search(mark_pat, result_str)
        if mm:
            start = mm.end()
            end = len(result_str)
            for stop_pat in [rf"\n\*\*标题\s*[{chosen}][^\n]*\*\*", r"\n\*推荐", r"\n\*\*推荐"]:
                sm = re.search(stop_pat, result_str[start:])
                if sm and start + sm.start() < end:
                    end = start + sm.start()
            raw = result_str[start:end].strip()
            raw = re.sub(r"[「」『』\*]", "", raw)
            raw = re.sub(r"\s+", " ", raw).strip().lstrip("：:")
            if 5 < len(raw) < 50:
                return raw[:40]
    return ""


def write_single_article(topic: str, ts: str = None, index: int = 1, total: int = 1, output_dir: str = None, platforms: list = None) -> dict:
    """生成单篇文章并保存，返回结果摘要"""
    if ts is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    if output_dir is None:
        output_dir = CACHE_DIR

    prefix = f"[{index}/{total}]" if total > 1 else ""
    safe_print(f"\n{prefix} Writing: {topic}")

    try:
        result = kickoff(topic, platforms=platforms or [])
        result_str = str(result.raw) if hasattr(result, 'raw') else str(result)
    except Exception as e:
        safe_print(f"  FAILED: {e}")
        return {"topic": topic, "status": "FAILED", "error": str(e)}

    # 优先用 Writer 自取的标题做文件名，否则用原始主题
    title = extract_title_from_result(result_str)
    safe_topic = re.sub(r'[\\/:*?"<>|]', '_', title or topic)
    if len(safe_topic) > 30:
        safe_topic = safe_topic[:30]
    saved = {}

    full_path = save_file_to(result_str, f"{ts}_{safe_topic}_{index}.txt", output_dir)
    saved["txt"] = full_path

    html_content = extract_html_from_result(result_str)
    # 处理图表
    chart_files, marker_to_file = process_charts(result_str, output_dir)
    if chart_files:
        saved["charts"] = chart_files

    if html_content:
        if marker_to_file:
            html_content = embed_charts_in_html(html_content, marker_to_file)
            safe_print("  Charts embedded into HTML")
        html_path = save_file_to(html_content, f"{ts}_{safe_topic}_{index}.html", output_dir)
        saved["html"] = html_path

    # 多平台输出提取
    plat_outputs = extract_platform_outputs(result_str)
    if plat_outputs:
        for plat_name, plat_content in plat_outputs.items():
            plat_filename = f"{safe_topic}_{plat_name}.md"
            plat_path = save_file_to(plat_content, plat_filename, output_dir)
            saved.setdefault("platforms", {})[plat_name] = plat_path

    size_kb = os.path.getsize(full_path) / 1024
    safe_print(f"  OK -> {full_path} ({size_kb:.1f} KB)")

    return {
        "topic": topic,
        "status": "OK",
        "files": saved,
        "size_kb": size_kb,
    }


def load_topics_from_file(filepath: str) -> list:
    """从文件读取主题列表，每行一个"""
    topics = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                topics.append(line)
    return topics


def generate_angle_topics(base_topic: str, count: int) -> list:
    """为同一个主题生成不同角度变体"""
    angles = [
        "新手入门指南", "避坑指南", "实战案例", "工具推荐",
        "误区纠正", "效率翻倍秘籍", "行业趋势", "对比横评",
        "从零到一", "大佬经验谈", "省钱攻略", "时间管理",
        "心理剖析", "数据说话", "反常识观点", "底层逻辑",
        "方法论总结", "未来展望", "痛点解决", "高阶玩法",
    ]
    topics = []
    for i in range(min(count, len(angles))):
        topics.append(f"{base_topic} - {angles[i]}")
    for i in range(len(angles), count):
        topics.append(f"{base_topic} (角度{i+1})")
    return topics


def main():
    parser = argparse.ArgumentParser(
        description="WeChat Article AI Crew - Multi-Agent Collaboration via CrewAI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "topic",
        nargs="?",
        help="Article topic (single mode)",
    )
    parser.add_argument("--topic", dest="topic_flag", help="Article topic (alternative)")
    parser.add_argument("--file", "-f", help="Batch: file with one topic per line")
    parser.add_argument("--count", "-n", type=int, help="Batch: generate N articles on the same topic")
    parser.add_argument("--parallel", "-p", type=int, default=3, help="Max parallel workers (default: 3)")
    parser.add_argument("--output", "-o", help="Custom output file path (single mode only)")
    parser.add_argument("--platforms", default="", help="Sync to: zhihu,toutiao,xueqiu (comma separated, default: none)")

    args = parser.parse_args()

    # 平台列表
    platforms = [p.strip() for p in args.platforms.split(",") if p.strip()]

    # ── 确定主题列表 ──
    topics = []

    if args.file:
        if not os.path.exists(args.file):
            safe_print(f"ERROR: File not found: {args.file}")
            sys.exit(1)
        topics = load_topics_from_file(args.file)
        safe_print(f"Loaded {len(topics)} topics from {args.file}")

    elif args.count and args.count > 1:
        base = args.topic_flag or args.topic or "AI如何改变职场"
        topics = generate_angle_topics(base, args.count)
        safe_print(f"Generated {len(topics)} angle topics for: {base}")

    else:
        base = args.topic_flag or args.topic or "AI如何改变职场"
        topics = [base]

    total = len(topics)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    batch_dir = os.path.join(CACHE_DIR, ts)
    os.makedirs(batch_dir, exist_ok=True)

    safe_print(f"\n{'='*60}")
    safe_print(f"  WeChat Article AI Crew{' - BATCH MODE' if total > 1 else ''}")
    safe_print(f"  Articles: {total} | Workers: {args.parallel}")
    safe_print(f"  Output: {batch_dir}")
    safe_print(f"{'='*60}")

    # ── 执行 ──
    if total == 1:
        result = write_single_article(topics[0], ts, output_dir=batch_dir, platforms=platforms)
        files = result.get("files", {})
    else:
        results = []
        workers = min(args.parallel, total)

        safe_print(f"\nStarting {total} articles with {workers} parallel workers...\n")
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {}
            for i, t in enumerate(topics, 1):
                future = executor.submit(write_single_article, t, ts, i, total, batch_dir, platforms)
                futures[future] = i

            for future in as_completed(futures):
                try:
                    r = future.result()
                    results.append(r)
                except Exception as e:
                    i = futures[future]
                    safe_print(f"[{i}/{total}] FAILED: {e}")
                    results.append({"topic": f"task_{i}", "status": "FAILED", "error": str(e)})

        # ── 汇总 ──
        ok = [r for r in results if r["status"] == "OK"]
        failed = [r for r in results if r["status"] == "FAILED"]
        safe_print(f"\n{'='*60}")
        safe_print(f"  BATCH SUMMARY")
        safe_print(f"  Total: {total} | Success: {len(ok)} | Failed: {len(failed)}")
        safe_print(f"  Output: {batch_dir}")
        safe_print(f"{'='*60}")

        if ok:
            total_kb = sum(r.get("size_kb", 0) for r in ok)
            safe_print(f"\n  HTML files ready for WeChat:")
            for r in ok:
                html_path = r.get("files", {}).get("html", "")
                safe_print(f"    {os.path.basename(html_path)}")

        if failed:
            safe_print(f"\n  Failed topics:")
            for r in failed:
                safe_print(f"    - {r['topic']}: {r.get('error', 'unknown')}")

        return results


if __name__ == "__main__":
    main()
