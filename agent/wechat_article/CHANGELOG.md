# Changelog

## [v0.4.1] - 2026-06-14
### Changed
- **默认仅微信版**：`python main.py "话题"` 不触发多平台适配
- 多平台同步需显式开启：`--platforms zhihu,toutiao,xueqiu`
- Agent LLM 按角色差异化 max_tokens：Researcher 2048 / Writer 4096 / Editor 3072 / Publisher 2048
- Task 描述精简 ~40%，去掉 Writer 重复合规清单（仅 Editor 检查）
- Researcher/Writer/Publisher 设 `verbose=False`，减少控制台噪音
### Token 节省
- 默认模式：5 API calls → 4 API calls（-20%）
- 每篇文章净省 ~8000 token（多平台调用 + 描述精简）

## [v0.4.0] - 2026-06-14
### Added
- 多平台适配作为第5个Task（多平台适配师），不再依赖main.py外部调用
- 5 Agent × 5 Task 流水线：Researcher → Writer → Editor → Publisher → PlatformAdapter
- 知乎/今日头条/雪球三版本自动输出为 `{选题}_{平台}.md`
- PlatformAdapter 独立 LLM（max_tokens=8192）避免三平台输出截断
- 图表自动嵌入 HTML（base64），同时保留外部 PNG 文件

## [v0.3.2] - 2026-06-11
### Fixed
- 时效性修复：所有 Task 注入当前日期 `{today}`，LLM 不再使用过期人物/数据
- Writer Task：严禁投资建议/诱导转发/免责声明等触发微信营销审核的话术
- Editor Task：新增"营销推广合规检查"为第二高优先级，自动过滤股票推荐类表述
- 文件输出统一到时间戳子目录（`_cache/20260612_234603/`）
- HTML 提取修复：支持未闭合 code block 场景

### Changed
- 内置知识库新增 SpaceX/特斯拉等真实数据

## [v0.3.1] - 2026-06-11
### Added
- ChartTool：matplotlib 图表自动生成，支持柱状图/折线图/饼图
- Writer prompt 新增 `[chart:bar|...]` / `[chart:line|...]` / `[chart:pie|...]` 语法
- 文章生成后自动扫描图表标记并渲染 PNG，保存在 `_cache/`
- 所有核心文件添加 Version 标记

### Changed
- Tavily API Key 集成到 .env 自动加载

## [v0.3.0] - 2026-06-11
### Added
- 批量生成：`--count 20` 同主题多角度、`--file topics.txt` 文件批量
- 并发执行：`--parallel N` 多线程加速
- Tavily 实时搜索集成（`TAVILY_API_KEY`）
- 自动保存 HTML 到 `_cache/`，时间戳子目录隔离

### Changed
- `main.py` 重构支持单篇/批量两种模式
- `.env` 配置文件加载

## [v0.2.0] - 2026-06-10
### Added
- CrewAI 多 Agent 协作框架：Researcher / Writer / Editor / Publisher
- Sequential 四阶段流水线：研究 → 撰写 → 审核 → 发布
- 微信 API 工具（WeChatTool）：access_token / 上传素材 / 创建草稿
- Playwright 浏览器自动发布（PlaywrightPublisher）
- 内置知识库搜索兜底
- Markdown → 微信 HTML 格式转换（15px / #3f3f3f / 1.75em）
- CLI 入口 `main.py`

## [v0.1.0] - 2026-06-09
### Added
- 初始项目：SimpleAgent Demo（`agent/demo/`）
- agent.py / brains.py / tools.py 三层架构
