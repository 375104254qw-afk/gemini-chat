# Gemini `ca39a71` 审核意见落地回执（2027-01-02 12:50 SGT）

> 全程 `SHADOW ONLY`。审核回执已归档：`runs/local/retrospective/2027-01-02_gemini_unlimited_war_audit_reply.md`

## 一、6 处数据/文案硬伤全部修复
1. **硬伤 A `close < week_low` 倒挂**：周报 10 标的 `close` 恢复为标准周收价（NVDA 133.36 / XAU 3580.99 / GOOGL 279.47 / TEM 63.55 / UNITREE 101.22 / SPCX 151.94 / ANT 141.70 / ZHONGJI 51.89 / SNDK 82.61 / CXMT 5.35），断言 10/10 满足 `week_low <= close <= week_high`；新增 `live_price_sgt` + `live_price_label: "12:25 SGT"`，PDF 总览表与每只标的价格框同时显示「周收价 ｜ 12:25 SGT 实时」。
2. **硬伤 B 排名错位**：周报/月报顶层 `priority_ranking` 统一为 `#1 NVDA > #2 XAU > #3 GOOGL > #4 TEM > #5 UNITREE ｜ #6 SPCX / #7 ANT ｜ #8 ZHONGJI / #9 SNDK / #10 CXMT`，与月报 `symbol_strategies[].rank` 100% 一致（脚本断言）。
3. **XAU 旧文案**：删除 `美以伊摩擦【待核】`，`fundamentals` / 月报 `dec_news_chain` 改为实锤战事口径；补入 **1/8–1/14 大宗商品指数年度再平衡（约 50 亿美元被动买盘）** 与 **1/3 民主党接管新国会（限战立法/停火回吐双向风险）**，`breaking_alert_body` 同步。
4. **NVDA / GOOGL**：补入伊朗警告把海湾数据中心与海底光缆列为反击目标；GOOGL 补入 1/1 起 Gemini 3.8 / 3.6 Flash API 提价至 2 倍。
5. **SPCX / TEM**：SPCX 协议精确为「2027 年 1 月起进入 90 天提前解约通知窗口」；TEM 补入阿斯利康 5 年合作 1/1 生效 + 1/11 JPM 大会，修正“缺乏本体催化”并提示叠加 PCR 4.172 的逼空风险。
6. **ANT**：补入 Sift 外传只涉个人/Team/Enterprise（不涉 Claude API / Bedrock / Vertex AI / Claude Code / 政府版）与 1/19 约 3.53 亿股二次解禁；`breaking_alert_body`、周报 `one_liner`、月报 `jan_stance` 统一为「1/4–1/6 严守 EXIT_ALERT_ONLY（禁抄底、禁无形态裸空防 -1.47% 负费率轧空），仅在 146.1–148.4 确认形态或 1/7 解禁满 48h 后重评」。

## 二、Ollama 地缘新闻防幻觉规则（`apps/executor_qwen/worker.py`）
- 规则 1 `RAW_HEADLINE_FIRST`：`Breaking_War_Macro` / `Breaking_CN_Geopolitics` / `Geopolitics` 中文标题直接保留原题，不经 LLM 观点润色；超长（>1.8x 且 >120 字）或命中套话时回退原题。
- 规则 2 冲突 × 和平套话互斥闸门：命中冲突词且摘要含“缓解/缓和/降低…风险/强化…安全/长期利好”等，触发 `SUMMARY_HALLUCINATION_REJECTED` 回退原题并打印告警。
- 规则 4 Prompt 硬约束：只写【主体+动作+关键数字】，禁止评论性套话，冲突事件严禁描述为缓和/利好。
- 历史已落盘摘要：周/月报渲染层调用 `strip_rendered_conflict_boilerplate()` 剔除套话句，保留首句事实。
- 规则 3（实体/数字防篡改抽检）本次仅实现“长度 1.8x”部分，新增实体/数字比对留待下一轮。
- 新增 `tests/test_news_anti_boilerplate.py` 5 项；全量 **183 passed, 0 failed**。

## 三、终稿
- 周报 27 页（1.93 MB）、月报 34 页（2.59 MB）。渲染后 HTML 校验：`有助于缓解中东` 0 处、`美以伊摩擦【待核】` 0 处。
- 已知残留：部分非冲突句的泛化套话（如“为区域数字经济带来新机遇”）仍在原始 T3 摘要中，待规则 3 完整落地后随新批次自然替换。

## 四、永久规范
已写入 `trading-decision-desk/AGENTS.md` 与 `decision-cycle/SKILL.md` 第 6 节：放开页数、T-0 实时补采 + 14 天排雷日历、正文去工程化、现货合约分轨、周收价与实时价分列。
