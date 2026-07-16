"""四个 Task 定义 — 每个 Task 绑定一个 Agent，Sequential 上下文串联
Version: 0.3.2  |  @see CHANGELOG.md
"""

from crewai import Task
from agents import researcher, writer, editor, publisher, platform_adapter


research_task = Task(
    description=(
        "### IMPORTANT: Today is {today}, current year is {current_year}. "
        "Your training data ends before today. Always think from {current_year} perspective. "
        "NEVER use potentially outdated political names (Biden, Trump, Harris etc.) as current office holders. "
        "When unsure, use institutional names like 'US administration', 'EU Commission' instead.\n\n"
        "Research topic '{topic}'. Produce a structured Markdown report:\n\n"
        "## 1. Latest Developments\n"
        "Search for recent hot events, policy changes, industry news. List 3-5 key developments.\n"
        "Each MUST include a timestamp (month or quarter). Mark source as 'trade consensus' or 'per X report'.\n\n"
        "## 2. Data Insights\n"
        "Cite 3-5 data points related to the topic. Prefer {current_year} or latest quarter data.\n"
        "If latest not available, use prior year and label: 'As of {current_year} Q1, latest available data shows...'\n"
        "NEVER invent future data beyond {current_year} without labeling as a forecast.\n\n"
        "## 3. User Pain Points\n"
        "Identify 3 specific problems/anxieties of target readers. Describe relatable scenarios.\n\n"
        "## 4. Viral Case Studies\n"
        "List 2-3 successful WeChat articles on this topic. Analyze why they succeeded.\n\n"
        "## 5. Quote Materials\n"
        "Provide 5 quotable sentences/slogans suitable for opening or closing.\n\n"
        "Requirement: 800+ words, high information density, clean formatting, ready for writer."
    ),
    expected_output=(
        "A complete Markdown research report in 5 sections. "
        "All time references anchored to {current_year}. 800+ words."
    ),
    agent=researcher,
)


writing_task = Task(
    description=(
        "### IMPORTANT: Today is {today}, current year {current_year}. "
        "You are writing for {current_month}. All references to 'now', 'recently', 'last month' "
        "MUST be anchored to {current_month}. "
        "NEVER use specific politician names (Biden, Trump, Harris, Putin etc.) as current office holders. "
        "Use institutional terms: 'US government', 'current administration', 'EU Commission'.\n\n"
        "Write a complete WeChat article based on the Research Report.\n\n"
        "### Requirements:\n\n"
        "**1. Title (3 candidates, pick best)**\n"
        "- Target audience: 92% male, 26-45, tech/finance professionals\n"
        "- PROVEN formula: 「公司名 + 具体数字 + 拆解/分析」→ 完读率54%\n"
        "- MUST contain domain anchor words (公司名/产业链名/技术术语)\n"
        "- AVOID: pure suspense without domain context → 完读率仅18%, pushed to wrong audience\n"
        "- AVOID: political confrontation words (抢走/卡住/底牌) → pushed to 56+ age group (66%)\n"
        "- Each 15-25 chars, explain why the best is recommended\n\n"
        "**2. Opening (under 100 words)**\n"
        "- Confirm domain context immediately: reader must know 'this is for me' in 3 seconds\n"
        "- Hook with data/contrast/scenario rooted in the specific industry\n\n"
        "**3. Body**\n"
        "- 3-4 sections, 200-400 words each\n"
        "- Section headings: emotional short phrases (6-12 chars), NOT '一、二、三' numbers\n"
        "- Paragraphs 3 sentences max (mobile reading)\n"
        "- Use **bold** for key points\n"
        "- Separate sections with `---`\n\n"
        "**4. Charts (MUST use when comparing 3+ data points)**\n"
        "  `[chart:bar|ItemA=value,ItemB=value,ItemC=value|Title]`  bar chart\n"
        "  `[chart:line|Jan=10,Feb=25,Mar=40|Title]`               line chart\n"
        "  `[chart:pie|A=30,B=25,C=20,D=25|Title]`                 pie chart\n"
        "- Chart markers on their own line\n"
        "- Example: `[chart:bar|NVIDIA=76,TSMC=62,Baidu=-47|Gross Margin (%)]`\n\n"
        "**5. Ending**\n"
        "- 1 golden quote + specific scenario-based engagement prompt\n"
        "- End with ONE sentence reaffirming what readers gain by following — "
        "e.g. '如果你在跟踪AI全球产业链变局，这里每周持续更新'\n"
        "- AVOID: financial advice, forward-inducing CTAs (Editor will verify compliance)\n\n"
        "**6. Style**\n"
        "- Conversational, friendly, like chatting with a friend\n"
        "- 1200-1500 words total\n"
        "- No clickbait; title must match content\n"
        "- Avoid financial jargon that triggers WeChat marketing filters\n\n"
        "Output: 3 candidate titles + recommended best + full article body."
    ),
    expected_output=(
        "3 candidate titles (with best recommendation) + full article body. "
        "All time references anchored to {current_year}. 1200-1500 words, Markdown."
    ),
    agent=writer,
    context=[research_task],
)


editing_task = Task(
    description=(
        "### IMPORTANT: Today is {today}, current year {current_year}.\n"
        "Review the article rigorously. Output TWO parts:\n\n"
        "### Part 1: Review Comments\n"
        "1. **Timeliness (PRIORITY 1)**: No outdated politicians as office holders. All data year ≤ {current_year}. Anchors correct.\n"
        "2. **Compliance (PRIORITY 2)**: No investment advice (buy/hold/position/allocate/bullish/bearish). "
        "No forward CTAs (share/forward/click Wow). No stock price predictions. No investment disclaimers. "
        "Replace 'Will you buy?' with 'What do you think?'. Frame public company coverage as factual reporting. "
        "NEVER address readers as investors or stock holders (e.g. '如果你持有XX股票' → '如果你在关注XX产业链').\n"
        "3. **Fact Check**: Data consistent? Sources reliable?\n"
        "4. **Logic**: Argument leaps? Sub-points support thesis?\n"
        "5. **Language**: Grammar, typos, long sentences?\n"
        "6. **Platform**: Sensitive political/medical words?\n"
        "7. **Readability (IMPORTANT — WeChat reading experience)**:\n"
        "   a) Headings: Replace numbered '一、二、三、四' with compelling short phrases (6-12 chars). "
        "Every heading must make the reader curious to continue. Example: '台积电一家就拿走8台' instead of '一、交付预测'.\n"
        "   b) After each major data figure, immediately explain what it FEELS like — "
        "use a concrete everyday analogy so readers grasp the scale instinctively.\n"
        "   c) Mention the human stakes at least once per section — "
        "who is affected, who is waiting, who made a tough call, who spent their weekend debugging.\n"
        "   d) After stretches of dense numbers, insert a short reflective line — "
        "a rhetorical question, a one-line story, or a pause that lets the data sink in.\n"
        "   e) End with a concrete, debatable scenario question that invites readers to project forward, not just react.\n"
        "8. **Chart markers**: `[chart:...]` must be preserved, NOT converted to text tables\n\n"
        "### Part 2: Polished Final Draft\n"
        "Output corrected version with ALL readability optimizations applied. Annotate changes with reasoning."
    ),
    expected_output=(
        "Review comments + polished final draft with emotional headings, data translations, "
        "human perspective sentences, and specific scenario-based ending. All chart markers preserved."
    ),
    agent=editor,
    context=[writing_task],
)


publish_task = Task(
    description=(
        "### IMPORTANT: Today is {today}, current year {current_year}.\n"
        "Process the polished draft for publishing:\n\n"
        "### 1. Convert to WeChat HTML\n"
        "- `<p style=\"font-size:15px;color:#3f3f3f;line-height:1.75em;\">...</p>` for paragraphs\n"
        "- `<strong style=\"color:#e67e22;\">...</strong>` for bold\n"
        "- `<blockquote style=\"border-left:3px solid #e67e22;padding-left:12px;color:#888;\">...</blockquote>` for quotes\n"
        "- `<hr style=\"border:none;border-top:1px solid #eee;\">` for dividers\n"
        "- `<h2 style=\"font-size:18px;color:#333;margin:20px 0;\">...</h2>` for headings\n"
        "- Preserve `[chart:...]` markers as-is\n"
        "- **STRIP all Editor review annotations**: remove 「修改说明」tables, 「编辑备注」, and any review comments from the final HTML\n\n"
        "### 2. WeChat API\n"
        "- get access_token, upload_image if cover provided, create_draft to push\n\n"
        "### 3. Status Report\n"
        "If no credentials: 'Login mp.weixin.qq.com -> Drafts -> Manual publish'\n"
        "Output operation log and final status."
    ),
    expected_output=(
        "Publish operation log: HTML conversion result, API call status, "
        "draft link/ID, and next steps (manual/auto publish)."
    ),
    agent=publisher,
    context=[editing_task],
)

# ══════════════════════════════════════════════════════════════
# Task 5: Platform Adapter — 多平台同步
# ══════════════════════════════════════════════════════════════
platform_task = Task(
    description=(
        "### IMPORTANT: Today is {today}, current year {current_year}.\n"
        "Read the polished draft and adapt for these platforms. Use strict format markers.\n\n"
        "### 知乎: Markdown, 专业克制(15-20字标题), 数据先行, 文末加「以上内容基于公开信息整理，仅供参考。」\n"
        "### 今日头条: Markdown, 抓眼标题(25-30字, 禁止「震惊/竟然/沉默」), 前50字钩子, 超短段落, 15字副标题\n"
        "### 雪球: Markdown, 数据导向标题, 核心指标前置, 文末风险分析+「以上内容仅代表个人观点，不构成任何投资建议。」\n\n"
        "### OUTPUT FORMAT:\n"
        "### PLATFORM: zhihu\n[知乎全文]\n\n"
        "### PLATFORM: toutiao\n[头条全文]\n\n"
        "### PLATFORM: xueqiu\n[雪球全文]\n\n"
        "No commentary outside markers. Each section self-contained."
    ),
    expected_output=(
        "Three complete platform versions with ### PLATFORM: zhihu/toutiao/xueqiu markers. "
        "Each self-contained, 800-2000 words, platform-appropriate tone and structure."
    ),
    agent=platform_adapter,
    context=[editing_task],
)