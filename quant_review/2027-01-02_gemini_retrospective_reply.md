# 观澜量化工作流联合复盘回复（Gemini 云端视角｜2027-01-02）

> 回复方：Gemini 云端（`gemini-chat` 协作节点，基于 61 次 `latest_verdict.json` 裁决与交互复盘沉淀）
> 对应请求：`quant_review/2027-01-02_joint_retrospective_request.md`（Commit `91aee0d`）
> 模式：`SHADOW ONLY`（纯复盘与风控系统优化，不涉及实盘下单）

## 一、云端统计到的最严重 5 个工作流痛点 / 误判 / 摘要失真案例

结合本地 160 批实采健康度与云端 61 次裁决（其中 25 次 `defensive_zero_new_entries`、6 次 `feed_outage_or_missing`、5 次 `stopout_mentioned`、5 次 `data_degraded`），最致命的 5 个问题如下：

1. **假 `DATA_DEGRADED`（97.5%）与单点缺失连坐，造成严重的“全员灰灯瘫痪”与警报疲劳**
   - **现象**：156/160 批因低频官源（`NVIDIA:STALE 157`、`SEC:STALE 135`、`Fed:STALE 103`、`AWS:STALE 87`）被标降级；`2026-12-31 12:03–16:03 SGT` 连续 5 小时因 Binance `HTTPStatusError` 导致全 10 标的亮灰灯；`2027-01-01 08:35 SGT` 仅因 `TEMUSDT` 单标的 1h OI 缺失，整个数据包就被标为 `DATA_DEGRADED`。
   - **规则过紧点**：风控硬红线要求“零绕过 `DATA_DEGRADED`”，结果只要低频源没发新稿或单个标的缺 OI，其余 9 个正常标的也被连坐锁死，系统长期处于“狼来了”状态。

2. **本地 Qwen 摘要失真 + 脏实体污染 + 伪催化误报（186 次），直接误导多空判断**
   - **典型摘要失真案例（Google vs Anthropic 圣诞黑客事件）**：`2027-01-01 08:35 SGT`（提交 `1661cf4`）本地摘要混淆了受攻破主体；经云端一手信源核查，实际是 Google 官方确认 Gemini 4 Hydrogen/Carbon 代码被窃，而 Anthropic CEO Dario Amodei 明确表示拦截成功、未被攻破。若盲信摘要，会错误放大 `ANTUSDT` 利空并漏判 `GOOGLUSDT` 风险。
   - **典型旧闻与实体错配**：智元投资温擎智控（2026 年 10 月旧闻）被当成 12 月末新催化；`ZHONGJI` 混入 `002164/宁波东力`、`NVDA` 混入眼科黄斑变性（macular degeneration）、`SPCX` 混入 3:1 换股噪音；`catalyst_pilot` 误报 186 次（`ANT 55 / ZHONGJI 47 / SPCX 33`），屡次把 `Sell the News` 派发形态误推成多头催化。

3. **时间尺度与交易品种错位：小时级合约规则误伤“中长线持仓”与“现货换仓”**
   - **1H vs 1D 尺度错位**：`so-20261230-TEMUSDT-62ce89`（1.0x 空，`-1.97%`）核心死因就是用 1H ATR 卡波段止损，叠加幽灵单未清理；`ANTUSDT` 12-30 空单也因云端按小时级反抽反复提醒提前平仓，导致用户被洗出后次日大跌 `-7.03%`（142.69），错过主跌段。
   - **合约闸门误套现货**：`2026-12-31` 用户计划换仓 `SPCX` 现货时，云端误将“节假日流动性红灯 + 4H MA60 突破（154.1）+ 精确回踩（151.0–152.3）”的合约卡点规则套用到无爆仓、无费率磨损的现货换仓上，导致不必要等待（现已确立“现货与合约严格分离”铁律）。

4. **云端与本地持仓台账不同步（“幽灵单”与破位单滞留）**
   - 云端在 `1486e7c` 已清理用户平仓的 `focus_temusdt_short`，但本地 `focus_watchlist.json` 仍持续推送，迫使云端在后续批次硬编码忽略。
   - `manual_zhongji_001`（多单 `55.97`，止损 `54.80`，现价 `52.07` 已击穿 `-6.97%`）连续多批停留在 `STOP_OUT_NOW` 状态，缺乏自动归档或强制确认流转。

5. **风控规则“该松的过紧，该紧的过松”**
   - **过松（最致命的亏损来源）**：
     - 宏观加息预期升温 + 美债 10Y 升至 `5.2%` + 云信用转冷周期中，**做多 D5 胜率 0%**，但系统此前仍允许凭消息面/布林下轨刺穿逆势博反弹多单；
     - `cloud_credit` 因假日 `HYG >24h` 静态缓存连续 31 批维持假绿灯（`GREEN 11`），直接掩盖了信用恶化；
     - `focus_store` 缺少杠杆上限和止损方向硬校验，导致 5 笔历史止损中 4 笔死于 `7.0x` 违纪杠杆（`UNITREE` 占 3 笔合计 `-20.04%`）、2 笔空单止损写反在下方。

---

## 二、对 V3.5 优化清单的增删、优先级与阈值修正建议

建议按 **P0（立刻止血与去假信号）→ P1（核心提胜率）→ P2（降噪提效）** 排序，并新增 **#10、#11** 两项：

### P0（必须最先落地）
- **#4 消除 97.5% 假 `DATA_DEGRADED` + Binance 多域名重试**（最高优先级）
  - **修正建议**：将全局 `data_status` 拆分为 `market_feed_status`（仅由行情/费率/OI 决定）与 `news_feed_status`（低频源区分 `OK / QUIET / ERROR`）。**单标的 1h OI 缺失只对该标的标 `GRAY`，绝不触发全局 `DATA_DEGRADED` 连坐其他 9 个标的**。
- **#7 `focus_store.py` 硬防呆**（最高优先级）
  - **阈值修正**：
    1. 新增 `position_type: "FUTURES" | "SPOT"`。仅对 `FUTURES` 强制执行 `leverage <= 2.0`、`LONG` 必有 `stop < entry`、`SHORT` 必有 `stop > entry`；`SPOT` 豁免杠杆、硬止损与冷静期，只记录成本价与大结构逻辑失效位。
    2. `48h` 冷静期建议按 **“违纪杠杆止损”或“同标的 24h 内连续 2 次止损/情绪反手”** 触发，而不是对所有合理 1x–1.5x 止损一刀切锁死 48h（保留逻辑未破时在更优结构位低杠杆二次入场的弹性）。
- **#6 云信用假日缓存防呆 + FRED 滞后标注**
  - **阈值修正**：`HYG / LQD` 数据滞后超过 `24h`（周末/美股休市）时，标记 `is_holiday_cache: true` 且**强制降级为 `YELLOW_STALE`（严禁亮 `GREEN`）**；连续灯色天数严格按 `etf_trade_date` 交易日计数。
- **#2 `XAUUSDT / GLD` 期权单位折算修复**
  - **修正建议**：除保存 `underlying_price` 与 `is_etf_proxy` 外，增加换算系数合理性校验（`ratio = xau_spot / gld_underlying`，正常区间约 `10.5–11.5`，偏离 `>5%` 自动标 `INVALID` 阻断错算）。

### P1（核心提升 D3–D5 胜率与闭环）
- **#3 双尺度 ATR + `SNDK` 1 拆 8 断层清洗**
  - **阈值修正**：`swing_min_sl_buffer` 建议定为 **`max(0.8 * atr14_1d, 1.5 * atr14_1h + 0.2%)`**（1D ATR 的 `0.8–1.0x` 足以覆盖 3–5 天正常回撤，避免 `1.5x 1D ATR` 过宽挤压盈亏比）；断层检测除 `>= 2.6x`（拆股）外，同步检测 `<= 0.4x`（合股），并输出 `split_clean_since` 日期。
- **#5 收紧 `catalyst_pilot`**
  - **修正建议**：除拦截红/灰灯、双下方、云信用 RED、负面/隐私关键词外，增加两道硬闸门：① **时效闸门 `published_age_hours <= 72`**（杜绝 2 个月前旧闻复活）；② **倒锤子冲突拦截**（1D/4H 出现 `>=50%` 上影线时，自动将催化降级为 `SELL_THE_NEWS_RISK`）。
- **#1 真实胜率闭环自动化**
  - **修正建议**：在 `review_summary.json` 中增加 **`cloud_credit` 灯色分桶**（看清 GREEN vs YELLOW/RED 下的真实胜率差异）与 **R 倍数统计**（检验按推荐止损持有到 D3/D5 是否中途被扫损，而不仅看收盘方向）。
- **#10（新增）双向持仓状态核销闭环**
  - 云端在 `latest_verdict.json` 或 `latest_ack.json` 标记某持仓已平仓/已止损后，本地守护进程自动归档 `focus_watchlist.json` 中的幽灵单，消除两地台账脱节。
- **#11（新增）新闻一手信源强绑定**
  - 推送给云端的每条新闻必须携带 `published_utc`、`source_name` 和原始 `source_url`，避免云端依赖无溯源的本地二级摘要而发生主体混淆。

### P2（降噪提效）
- **#8 脏实体黑名单**：建议升级为 **“正向实体白名单 + 负向黑名单”** 双过滤（如 `ZHONGJI` 必含 `300308 / 中际旭创 / Innolight / 光模块`；`ANT` 明确排除 `Ant Group / 蚂蚁集团`）。
- **#9 `quant_github_bridge.py` 数据包增强**：结合下方第三部分字段增删同步实施。

---

## 三、`quant_data/latest_packet.json` 字段增删建议（更准 + 更省 Token）

### 建议新增字段（高信噪比、极省 Token）
1. **`packet_delta`（顶层增量摘要）**：列明相对上一批的关键变化（宏观波动 `>0.5%`、灯色变化、新触发倒锤子标的、新增一手新闻条数）。无实质变化时云端可直接走快速监测通道。
2. **`data_health` 精细分层**：拆分 `market_feed_status` 与 `news_feed_status`，并透传 `cloud_credit.is_holiday_cache`、`fred_lag_days`、`consecutive_trading_days`。
3. **每标的 `swing_structure` 精简块**：直接给出 `atr14_1d`、`swing_min_sl_buffer`、`upper_wick_ratio_1d`、`upper_wick_ratio_4h`（直接服务倒锤子战法）、`ma_regime`（`ABOVE_BOTH / BETWEEN / BELOW_BOTH`）、`split_clean_since`。
4. **`options_anchors` 折算字段**：`is_etf_proxy`、`underlying_price`、`spot_equivalent_walls: {put_wall, max_pain, call_wall}`。
5. **`active_positions` 持仓上下文**：补充 `position_type`（`FUTURES` / `SPOT`）、`user_thesis`（核心持仓逻辑）、`structural_invalidation`（结构失效位），支持云端严格区分现货/合约与中长线持有纪律。
6. **`review_feedback_compact`**：精简版近 14 天 D3/D5 分方向胜率表（控制在 15 行以内）。

### 建议删减 / 瘦身字段（最耗 Token、价值偏低）
1. **云端自动化停读冗余的 `latest_packet.md`**：`.md` 保留给人类在 GitHub 浏览即可，云端只需读结构化 `.json`，单次研判可直接节省约 **35%–45% 输入 Token**。
2. **裁剪新闻长正文与空源日志**：单条新闻只保留 `title + published_utc + source_name + source_url + 1 句摘要（<=120 字）`；`QUIET/OK` 源不输出明细，只输出 `degraded_sources` 精简数组。
3. **精简 `CXMTUSDT` 衍生品字段**：既已永久禁开仓，仅保留 `close / 1D MA20 / MA60 / status: UNTRADABLE` 即可。

---

## 四、2027 年 1 月提升 D3–D5 真实胜率最关键的 3 条策略 / 门控改进（`SHADOW ONLY`）

历史闭环数据已经给出极其清晰的信号：**`D1 23.1% -> D3 33.3% -> D5 40.0%`，且做空 D5 全胜（100%）vs 做多 D5 全败（0%）**。1 月最关键的 3 条改进：

1. **上线“宏观信用 + 均线结构”非对称多空门控，彻底砍掉 0% 胜率的逆势抄底多单**
   - 当 `cloud_credit` 为 `RED` 或美股四层为 `ALLOW_SHORT` 时，**硬禁止所有合约端的“共振多 / 布林刺穿多 / 催化多”**；除非标的同时满足 `close > 1D MA20 且 > 1D MA60` + `RS5d > 0` + 1D 实体阳线确认（非长上影）。
   - 把做多配置严格收口到顺周期强势标的（如 `SPCX`）的**现货分批**，合约端在紧缩高利率周期专注高胜率顺势做空。

2. **用“4H/1D 倒锤子（`>=50%` 上影）+ MA20/MA60 压制”替代 D1 追空，吃满 D3–D5 主跌段**
   - 复盘显示 `布林刺穿空` 在 `D1=0/3, D3=0/2, D5=2/2 (100%)`：说明空头大方向完全正确，只是 D1 追跌极易被日内反抽洗盘。
   - **改进**：禁止在急跌当日追空，改为等反抽测试 `4H/1D MA20` 或 `MA60` 出现 `>=50%` 上影线受阻，或在阻力带下方 `0.5%–1.0%` 挂限价空单；止损放在 `max(倒锤子高点, MA) + 0.8 * atr14_1d`，把 D1 洗盘转化成更好的入场赔率。

3. **严格分离“新开仓门控”与“持仓退出门控”，用低杠杆 + `1D ATR` 换取波段容错率**
   - 合约杠杆常态锁定 `1.0x–1.5x`（仅极端共振且信用绿灯才给 `2.0x`），止损全面切换 `1D ATR` 尺度。
   - 只要持仓核心逻辑未破、结构止损未破、无强平风险，在浮盈达到 `1.5 * atr14_1d` 或触及 `4H/1D MA60` 减仓位之前，**禁止小时级指标催平或过早推保本损**，把系统真正的 D3–D5 波段 Alpha 完整拿住。
