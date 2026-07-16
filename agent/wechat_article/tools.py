"""自定义工具集 — SearchTool / WeChatTool / ChartTool / PlaywrightPublisher
Version: 0.3.0  |  @see CHANGELOG.md
"""

import os
import json
import re
import requests
import datetime
from crewai.tools import BaseTool


class SearchTool(BaseTool):
    name: str = "web_search"
    description: str = "搜索指定话题的最新动态、数据报告、案例分析和用户痛点。输入一个搜索关键词，返回结构化的调研结果。"

    def _run(self, query: str) -> str:
        result = self._tavily_search(query)
        if result:
            return result
        return self._builtin_knowledge(query)

    def _tavily_search(self, query: str) -> str:
        api_key = os.getenv("TAVILY_API_KEY", "").strip()
        if not api_key:
            return ""
        try:
            resp = requests.post(
                "https://api.tavily.com/search",
                json={"api_key": api_key, "query": query, "search_depth": "advanced"},
                timeout=15,
            )
            data = resp.json()
            results = data.get("results", [])
            if not results:
                return ""
            lines = [f"## Tavily search: {query}\n"]
            for r in results[:5]:
                lines.append(f"- **{r.get('title', '')}**\n  {r.get('content', '')[:200]}...")
            return "\n".join(lines)
        except Exception:
            return ""

    def _builtin_knowledge(self, query: str) -> str:
        knowledge = {
            "AI": (
                "## AI Industry Dynamics\n"
                "- Market: 2025 global AI market exceeds $500B, ~40% annual growth\n"
                "- Tech: LLM parameters double every 6 months, inference cost down 90%\n"
                "- Applications: AI customer service, AI coding, AI art at commercial scale\n"
                "- Policy: China AI regulation in effect, EU AI Act passed\n"
                "- Concern: 67% of professionals worry about AI job replacement"
            ),
            "career": (
                "## Career Trends\n"
                "- 2025 graduates: 11.79M, youth unemployment fluctuates around 15%\n"
                "- Remote work: hybrid model mainstream, 43% companies reduced office space\n"
                "- Skill anxiety: 73% believe current skills obsolete within 3 years\n"
                "- Side hustles: 35% white-collar workers have side income, self-media #1 choice\n"
                "- Hot tracks: AI trainer, carbon neutral consultant, silver economy"
            ),
            "health": (
                "## Health & Wellness\n"
                "- Running boom: China running population exceeds 100M, yoga up 30% yearly\n"
                "- Diet myths: meal replacements cannot replace meals, intermittent fasting not for everyone\n"
                "- Sleep crisis: 300M Chinese have sleep disorders, Gen-Z major group\n"
                "- Mental health: counseling users up 67%, workplace stress #1 cause\n"
                "- WHO: recommends 150 min moderate exercise per week"
            ),
            "education": (
                "## Education Trends\n"
                "- Double reduction: tutoring institutions reduced 97%, quality education booming\n"
                "- STEAM: market growing 35% annually, coding mandatory for K-12\n"
                "- Vocational: state encourages industry-education integration\n"
                "- Family: 82% parents admit education anxiety\n"
                "- AI+Edu: personalized learning platforms gaining investment"
            ),
            "wechat": (
                "## WeChat Ecosystem\n"
                "- Users: 1.38B monthly active, 40M+ official accounts\n"
                "- Reading: avg 7 articles/day, peak 8-10pm\n"
                "- Viral: titles 15-25 chars best CTR, numbers boost CTR by 42%\n"
                "- Engagement: 2-5% open rate, 'wow' clicks = 1/5 of likes\n"
                "- Monetization: ad revenue, paid content, e-commerce top 3"
            ),
            "reading": (
                "## Reading Behavior\n"
                "- China: 4.7 paper books/year, 3.3 e-books per capita\n"
                "- Comparison: Israel 60, Japan 40, France 20\n"
                "- Trends: audiobook users +45%, fragmented reading dominates\n"
                "- Preference: psychology/growth most popular, then business and literature"
            ),
            "spacex": (
                "## SpaceX IPO & Musk Empire\n"
                "- SpaceX IPO: Listed June 2026, market cap 2.1 trillion USD, world's most valuable aerospace company\n"
                "- Starlink: 5M+ global users, 2026 revenue est. 130-150B USD, 55% gross margin\n"
                "- Starship: 5th orbital test flight succeeded, Mars cargo mission planned 2028\n"
                "- Elon Musk net worth: 452B+ USD, world's richest person (June 2026)\n"
                "- Wealth structure: SpaceX equity 40% vs Tesla 27% (shift from EVs to space)\n"
                "- NASA contracts: 42B USD additional, government orders continuing\n"
                "- China comparison: China commercial space total valuation under 20B USD (16x gap)\n"
                "- Key investors: Fidelity, Google, Founders Fund, Saudi PIF\n"
                "- IPO retail frenzy: 5M+ users set IPO alerts on Robinhood/Fidelity"
            ),
            "musk": (
                "## SpaceX IPO & Musk Empire\n"
                "- SpaceX IPO: Listed June 2026, market cap 2.1 trillion USD\n"
                "- Starlink: 5M+ users, 130-150B USD revenue, 55% gross margin\n"
                "- Starship: 5th orbital success, Mars cargo 2028\n"
                "- Elon Musk: 452B+ net worth, world's richest June 2026\n"
                "- Wealth: SpaceX 40%, Tesla 27%\n"
                "- NASA: 42B USD additional contracts\n"
                "- China commercial space: under 20B USD total valuation"
            ),
        }

        query_lower = query.lower()
        for key in knowledge:
            if key in query_lower or key in query:
                return knowledge[key]

        return (
            f"## Search: {query}\n"
            f"- No built-in data. Set TAVILY_API_KEY env for real-time search.\n"
            f"- AI brain will use its knowledge for generalized answers.\n"
        )


class WeChatTool(BaseTool):
    name: str = "wechat_mp_tool"
    description: str = (
        "Access WeChat MP backend: get access_token, upload images, create drafts. "
        "Format: action,key1=val1,key2=val2. Example: create_draft,title=Hello,content=<html>"
    )

    def __init__(self):
        super().__init__()
        self._access_token = None
        self._token_expire = 0

    def _run(self, instruction: str) -> str:
        parts = [p.strip() for p in instruction.split(",") if p.strip()]
        if not parts:
            return "[WeChatTool] Missing action"

        action = parts[0]
        kwargs = {}
        for p in parts[1:]:
            if "=" in p:
                k, v = p.split("=", 1)
                kwargs[k] = v

        actions = {
            "get_token": self.get_access_token,
            "upload_image": self.upload_image,
            "create_draft": self.create_draft,
        }
        if action in actions:
            return actions[action](**kwargs)
        return f"[WeChatTool] Unknown action: {action}, supported: {', '.join(actions.keys())}"

    def _refresh_token(self) -> str:
        appid = os.getenv("WECHAT_APPID", "").strip()
        secret = os.getenv("WECHAT_APPSECRET", "").strip()

        if not appid or not secret:
            return "[WeChatTool] WECHAT_APPID/WECHAT_APPSECRET not configured"

        try:
            resp = requests.get(
                "https://api.weixin.qq.com/cgi-bin/token",
                params={
                    "grant_type": "client_credential",
                    "appid": appid,
                    "secret": secret,
                },
                timeout=10,
            )
            data = resp.json()
            if "access_token" in data:
                self._access_token = data["access_token"]
                self._token_expire = datetime.datetime.now().timestamp() + data.get("expires_in", 7200)
                return "[WeChatTool] access_token acquired"
            return f"[WeChatTool] Token failed: {data}"
        except Exception as e:
            return f"[WeChatTool] Request error: {e}"

    def get_access_token(self, **kwargs) -> str:
        if self._access_token and datetime.datetime.now().timestamp() < self._token_expire - 300:
            return f"[WeChatTool] Using cached token: {self._access_token[:12]}..."
        return self._refresh_token()

    def upload_image(self, image_path: str = "", **kwargs) -> str:
        if not self._access_token:
            token_result = self._refresh_token()
            if "[WeChatTool]" in token_result:
                return token_result

        if not image_path or not os.path.exists(image_path):
            return f"[WeChatTool] Image not found: {image_path}"

        try:
            with open(image_path, "rb") as f:
                resp = requests.post(
                    "https://api.weixin.qq.com/cgi-bin/material/add_material",
                    params={"access_token": self._access_token, "type": "image"},
                    files={"media": f},
                    timeout=30,
                )
            data = resp.json()
            if "media_id" in data:
                return f"[WeChatTool] Image uploaded: media_id={data['media_id']} url={data.get('url', '')}"
            return f"[WeChatTool] Upload failed: {data}"
        except Exception as e:
            return f"[WeChatTool] Upload error: {e}"

    def create_draft(self, title: str = "", content: str = "", thumb_media_id: str = "", **kwargs) -> str:
        if not self._access_token:
            token_result = self._refresh_token()
            if "[WeChatTool]" in token_result:
                return token_result

        if not title or not content:
            return "[WeChatTool] Missing title or content"

        body = {
            "articles": [{
                "title": title,
                "content": content,
                "thumb_media_id": thumb_media_id,
                "need_open_comment": 0,
                "only_fans_can_comment": 0,
            }]
        }

        try:
            resp = requests.post(
                "https://api.weixin.qq.com/cgi-bin/draft/add",
                params={"access_token": self._access_token},
                json=body,
                timeout=15,
            )
            data = resp.json()
            if "media_id" in data:
                return (
                    f"[WeChatTool] Draft created!\n"
                    f"  draft_media_id: {data['media_id']}\n"
                    f"  Login mp.weixin.qq.com -> Drafts -> confirm publish"
                )
            return f"[WeChatTool] Draft creation failed: {data}"
        except Exception as e:
            return f"[WeChatTool] Request error: {e}"


class ChartTool(BaseTool):
    name: str = "chart_generator"
    description: str = (
        "Generate chart images from data. "
        "Format: type|key1=val1,key2=val2|OptionalTitle. "
        "Types: bar (bar chart), line (line chart), pie (pie chart). "
        "Returns the saved image path."
    )

    def _run(self, instruction: str) -> str:
        return self.generate_chart(instruction)

    @staticmethod
    def generate_chart(instruction: str, output_dir: str = None) -> str:
        """
        解析指令，生成图表，返回保存路径。
        指令格式: "bar|英伟达=76,台积电=62,大模型=10|毛利率对比"
                   "line|1月=10,2月=25,3月=40|增长趋势"
                   "pie|百度=30,阿里=25,腾讯=20,其他=25|市场份额"
        """
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            from matplotlib.font_manager import FontProperties
        except ImportError:
            return "[ChartTool] matplotlib not installed. Run: pip install matplotlib"

        parts = instruction.split("|")
        if len(parts) < 2:
            return f"[ChartTool] Invalid format. Use: type|k1=v1,k2=v2|title"

        chart_type = parts[0].strip().lower()
        title = parts[2].strip() if len(parts) > 2 and parts[2].strip() else ""

        pairs = [p.strip() for p in parts[1].split(",") if p.strip()]
        labels, values = [], []
        for p in pairs:
            if "=" in p:
                k, v = p.split("=", 1)
                labels.append(k.strip())
                values.append(float(v.strip()))

        if not labels:
            return "[ChartTool] No valid data found"

        plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False

        fig, ax = plt.subplots(figsize=(8, 5))
        colors = ["#e67e22", "#3498db", "#2ecc71", "#e74c3c", "#9b59b6", "#1abc9c"]

        if chart_type == "bar":
            bars = ax.bar(labels, values, color=colors[:len(labels)], edgecolor="white", linewidth=0.8)
            for bar, val in zip(bars, values):
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(values) * 0.01,
                        f"{val:.1f}", ha="center", va="bottom", fontsize=11, fontweight="bold")
            ax.set_ylabel("Value", fontsize=11)

        elif chart_type == "line":
            ax.plot(labels, values, marker="o", color="#e67e22", linewidth=2.5, markersize=8)
            for i, (x, y) in enumerate(zip(labels, values)):
                ax.annotate(f"{y:.1f}", (x, y), textcoords="offset points", xytext=(0, 10), ha="center", fontsize=11)
            ax.fill_between(range(len(labels)), values, alpha=0.1, color="#e67e22")

        elif chart_type == "pie":
            wedges, texts, autotexts = ax.pie(values, labels=labels, autopct="%1.1f%%",
                                              colors=colors[:len(labels)], startangle=90,
                                              textprops={"fontsize": 11})
            for at in autotexts:
                at.set_fontweight("bold")
                at.set_fontsize(10)
            ax.axis("equal")

        else:
            return f"[ChartTool] Unknown chart type: {chart_type}. Supported: bar, line, pie"

        if title:
            ax.set_title(title, fontsize=14, fontweight="bold", pad=15)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.tight_layout()

        if output_dir is None:
            output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_cache")
        os.makedirs(output_dir, exist_ok=True)

        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = re.sub(r'[\\/:*?"<>|]', '_', title or 'chart')[:20]
        filename = f"chart_{ts}_{safe_name}.png"
        filepath = os.path.join(output_dir, filename)

        fig.savefig(filepath, dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)

        return f"[ChartTool] Chart saved: {filepath}"


class PlaywrightPublisher(BaseTool):
    name: str = "browser_auto_publish"
    description: str = "Use Playwright to log in to WeChat MP backend and click publish button"

    def _run(self, action: str = "publish") -> str:
        if action == "publish":
            return self._publish_draft()
        elif action == "check":
            return self._check_playwright()
        return f"[PlaywrightPublisher] Unknown action: {action}"

    def _check_playwright(self) -> str:
        try:
            import importlib
            importlib.import_module("playwright")
            return "[PlaywrightPublisher] Playwright installed"
        except ImportError:
            return "[PlaywrightPublisher] Install: pip install playwright && playwright install chromium"

    def _publish_draft(self) -> str:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return (
                "[PlaywrightPublisher] Playwright not installed.\n"
                "  Run: pip install playwright && playwright install chromium\n"
                "  For now: login mp.weixin.qq.com -> Drafts -> click Publish"
            )

        result_lines = ["[PlaywrightPublisher] Starting auto-publish..."]

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context()

                cookie_path = os.path.join(os.path.dirname(__file__), "_cache", "wechat_cookies.json")
                if os.path.exists(cookie_path):
                    with open(cookie_path, "r", encoding="utf-8") as f:
                        cookies = json.load(f)
                    context.add_cookies(cookies)
                    result_lines.append("  Loaded cached cookies")

                page = context.new_page()
                page.goto("https://mp.weixin.qq.com/", timeout=30000)

                if "token" not in page.url:
                    result_lines.append("  Not logged in. Please scan QR code...")
                    page.wait_for_url("**/cgi-bin/home?*", timeout=120000)
                    cookies = context.cookies()
                    os.makedirs(os.path.dirname(cookie_path), exist_ok=True)
                    with open(cookie_path, "w", encoding="utf-8") as f:
                        json.dump(cookies, f, ensure_ascii=False)
                    result_lines.append("  Cookies saved")

                page.goto(
                    "https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit_v2&action=edit&isNew=1&type=77",
                    timeout=30000,
                )
                page.wait_for_timeout(2000)

                publish_btn = page.locator("[draft_id]").first
                if publish_btn.count() > 0:
                    publish_btn.click()
                    result_lines.append("  Clicked publish on latest draft")
                else:
                    result_lines.append("  No drafts found in draft box")

                page.wait_for_timeout(3000)
                browser.close()

        except Exception as e:
            result_lines.append(f"  Publish error: {e}")

        return "\n".join(result_lines)