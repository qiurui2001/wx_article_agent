"""Crew 编排：组装 Agents + Tasks，Sequential 流水线启动
Version: 0.3.0  |  @see CHANGELOG.md
"""

import datetime
from crewai import Crew, Process
from agents import researcher, writer, editor, publisher, platform_adapter
from tasks import research_task, writing_task, editing_task, publish_task, platform_task


def build_crew(platforms: list = None) -> Crew:
    """构建微信公众号写作特工队"""
    if platforms is None:
        platforms = []
    agents = [researcher, writer, editor, publisher]
    tasks = [research_task, writing_task, editing_task, publish_task]
    if platforms:
        # 插入在 Publisher 之前，保证 publish_task 的输出成为 result.raw（含 HTML）
        agents.insert(-1, platform_adapter)
        tasks.insert(-1, platform_task)

    return Crew(
        agents=agents,
        tasks=tasks,
        process=Process.sequential,
        verbose=True,
    )


def safe_print(text: str):
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", errors="replace").decode("ascii"))


def kickoff(topic: str, platforms: list = None) -> str:
    """
    一键启动写作特工队
    :param topic: 文章主题关键词
    :param platforms: 需要同步的平台列表 (zhihu/toutiao/xueqiu)，默认空=仅微信
    :return: 最终产出（发布状态报告）
    """
    if platforms is None:
        platforms = []

    now = datetime.datetime.now()
    today_str = now.strftime("%Y年%m月%d日")
    current_year = str(now.year)
    current_month = now.strftime("%Y年%m月")

    safe_print("\n" + "=" * 60)
    safe_print(f"  WeChat Article AI Crew - Starting")
    safe_print(f"  Topic: {topic}")
    safe_print(f"  Mode: {'WeChat Only' if not platforms else 'WeChat + ' + ','.join(platforms)}")
    safe_print(f"  Time: {now.strftime('%Y-%m-%d %H:%M:%S')}")
    safe_print("=" * 60)

    crew = build_crew(platforms=platforms)

    try:
        result = crew.kickoff(inputs={
            "topic": topic,
            "today": today_str,
            "current_year": current_year,
            "current_month": current_month,
        })
    except Exception as e:
        safe_print(f"\n[ERROR] Execution failed: {e}")
        return str(e)

    safe_print("\n" + "=" * 60)
    safe_print("  [OK] All tasks completed!")
    safe_print("=" * 60)

    # 收集所有任务输出（不仅是最后一个），保证 HTML 和平台内容都可解析
    parts = []
    if hasattr(result, 'tasks_output'):
        for to in result.tasks_output:
            parts.append(to.raw if hasattr(to, 'raw') else str(to))
    elif hasattr(result, 'raw'):
        parts = [result.raw]
    elif hasattr(result, 'pydantic'):
        parts = [str(result.pydantic)]
    else:
        parts = [str(result)]
    return "\n\n" + "=" * 40 + "\n\n".join(parts)
