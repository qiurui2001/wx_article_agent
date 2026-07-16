# 微信公众号 AI 写作工坊 — 项目快照 v0.3.2

## 目录结构
```
agent/wechat_article/
├── main.py              # CLI入口 (单篇/批量/并发)
├── crew.py              # Crew编排 + kickoff (注入{date}变量)
├── agents.py            # 4个Agent: Researcher/Writer/Editor/Publisher
├── tasks.py             # 4个Task (含时效性+营销合规检查)
├── tools.py             # SearchTool/WeChatTool/ChartTool/PlaywrightPublisher
├── .env                 # DeepSeek + Tavily + WeChat凭证
├── .env.example         # 凭证模板
├── 架构分析.md
├── CHANGELOG.md
└── _cache/              # 运行时输出 (按时间戳子目录)
```

## 运行方式
```bash
python main.py "主题"                    # 单篇
python main.py --count 20 --parallel 5   # 20篇并发
python main.py --file topics.txt         # 文件批量
```
输出: `_cache/YYYYMMDD_HHMMSS/` 含 `.html` `.txt` `chart_*.png`

## 4 Agent 流水线 (Sequential)
| Agent | 工具 | 职责 |
|-------|------|------|
| Researcher | SearchTool (Tavily/知识库) | 研究报告 |
| Writer | — | 标题+正文+图表标记 |
| Editor | — | 时效性+合规+事实核查 |
| Publisher | WeChatTool | MD→HTML转换 + API草稿 |

## 已配置的API
- DeepSeek: 硬编码在 agents.py
- Tavily: 已配置在 .env
- WeChat: 未配置 (需 AppID+Secret)

## 已实现功能
- **图表** Writer 插入 `[chart:bar|label=val|title]` → 自动生成PNG
- **时效性** 注入 `{today}` 变量，禁止过期人物/数据
- **营销合规** Editor 自动过滤: 投资建议/诱导转发/免责声明

## 已知局限
- LLM编造数据 (未配Tavily时)
- 微信API未配置只能手动发布
- HTML有时未闭合 `</section>` (已自动补全)
- 并发时偶有输出丢失

## .env 配置
```
DEEPSEEK_API_KEY=your-deepseek-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com/
WECHAT_APPID=
WECHAT_APPSECRET=
TAVILY_API_KEY=your_tavily_key_here
```
