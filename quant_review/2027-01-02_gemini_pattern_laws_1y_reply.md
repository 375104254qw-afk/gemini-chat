# 一年期多因子实证规律联合共研回复（Gemini 云端视角｜2027-01-02）

> 回复方：Gemini 云端（`gemini-chat` 协作节点）
> 对应请求：`quant_review/2027-01-02_pattern_news_1y_request.md`（Commit `dab3e03`）
> 目标：为 V3.6 永久规律库与代码硬阈值固化提供最终共识

---

## 一、真规律 vs 制度依赖 / 过拟合噪音甄别

在评估胜率前，必须先锚定 2026 年的**无条件基线**（`baseline_all_bars_LONG`, N=2011）：D+5 多头基线胜率为 `46.1%`（H1 `50.2%` → Q4 **`40.5%`**），意味着无条件空头基线在 H1 约 `49.8%`、在 Q4 高达 **`59.5%`**。因此：**真做空 Alpha 必须同时跑赢 H1 的 `50%` 与 Q4 的 `59.5%`；而能在 Q4（多头基线仅 `40.5%`）打出 `60%–87.5%` 的做多规则，属于极稀缺的跨周期真 Alpha。**

### 1. 一级跨周期真规律（建议直接固化为 V3.6 核心规则）
- **【做空核心】`macd_bull_shrinking_SHORT`（N=388）**：D+5 `64.1%`（`-1.68%`），**MAE 仅 `-2.6%`**，H1 `60.9%` → Q4 `67.6%`。全报告样本最大、跨阶段最稳、回撤最小的动量衰竭空头因子。
- **【做空核心】`rally_ma20_bear_SHORT`（N=153）**：D+5 `60.7%`（`-0.85%`），**MAE 仅 `-2.1%`**，H1 `62.5%` → Q4 `58.5%`。赔率结构极佳的顺势反抽空点。
- **【做空核心】`ma20_cross_dn_all_SHORT`（N=108） & `4h_ma20_dn_with_d1_BELOW_BOTH_SHORT`（N=132）**：D+5/`+120h` 胜率 `61.8% / 62.2%`，MAE `-2.5% ~ -2.7%`，H1→Q4 稳定在 `56.6%–64.9%`。
- **【做空核心】`boll_up_reclaim_vol_ge_1.3x_SHORT`（N=75） & `climax_stall_ABOVE_BOTH_SHORT`（N=32）**：D+5 胜率 `61.3% / 62.5%`，MAE 均仅 `-3.0%`，H1→Q4 稳定 `57.9%–64.7%`。
- **【做空高赔率】`inv_hammer_vol_ge_1.3x`（N=25）**：D+5 `70.8%`（`-2.17%`，H1 `78.6%` → Q4 `60.0%`）。**关键边界**：泛长上影 `strict_upper_vol_ge_1.3x`（N=73）D+5 仅 `49.3%`，说明**必须是标准“倒锤子 + 放量 >=1.3x”才具备高胜率，不可泛化为普通长上影**；且其 MAE 为 `-4.5%`，须配宽止损。
- **【做多核心】`squeeze_break_up_vol_ge_1.3x_LONG`（N=23）**：D+5 `78.3%`（`+2.38%`，**MAE 仅 `-2.9%`**），H1 `78.9%` → Q4 `75.0%`。注意 D+10 回落至 `52.2%`，天然适合 **D+3~D+5 波段止盈**。
- **【做多核心】`TRUE_NEWS_BREAKOUT_LONG`（N=18）**：D+5 `77.8%`（`+3.92%`，MAE `-3.2%`），H1 `70.0%` → Q4 `87.5%`。因样本偏小（Q4 `n=8`），必须严格满足全部 5 项前置条件（直接一手利好 + 量比 `>=1.3x` + 涨幅 `>=2%` + 上影 `<30%` + 站稳 `1D MA20`），且首阶段标为 `CONFIRMED_PILOT` 持续追踪。
- **【恐慌均值回归（限现货/1x低倍）】`vix_ge_20_ALL_LONG`（N=448） & `rsi_le_30_BELOW_BOTH_LONG`（N=87）**：D+10 胜率 `64.0% / 64.4%`，H1→Q4 稳定 `59%–65%`。但因 D+5/D+10 MAE 高达 `-4.9% ~ -6.7%`，**只适合现货分批或 1.0x 低倍建仓，严禁高倍合约抄底**。

### 2. 制度依赖 / 样本受限规则（必须叠加宏观/环境过滤，严禁裸用）
- **`1d_4h_double_lower_band_out_SHORT`（N=190）**：+12h 胜率 `73.7%`，但 H1→Q4 分化极大（**H1 `47.1%` → Q4 `71.4%`**）。本质是“高利率/熊市下跌惯性”，**仅在 `us10y >= 4.5%` 或 `cloud_credit != GREEN` 时作为短线顺势空触发**；但其反面推论——**“双下轨外禁止盲目抄底”（+12h 胜率仅 `26.3%`）属于无条件铁律**。
- **`PRICED_IN_EVENT_SHORT`（N=104）**：同样高度依赖环境（**H1 `42.1%` → Q4 `71.7%`**），牛市里纳入指数/落地偶有二次挤空，需绑定 `us10y >= 4.5%` 或 `RSI >= 65 / 高位滞涨` 过滤。
- **`squeeze_break_dn_vol_ge_1.3x_SHORT`（N=35）**：H1 `34.8%` → Q4 `91.7%`，仅作熊市/紧缩周期加分项。
- **`oi30d_*` 四象限（每组 N=24–29，仅 Q4 数据）**：缺乏 H1 跨周期验证，暂仅作辅助加减分，不独立发信号。
- **`NEG_NEWS_BREAK_MA20_SHORT`（N=12，H1 n=1）**：逻辑极硬（D+3 `72.7%`、D+10 `81.8%`），但样本小，列为高置信辅助确认项。

### 3. 被彻底证伪、必须永久拉黑的 6 大陷阱
1. **`long_lower_ABOVE_BOTH_LONG`（N=53，D+10 仅 `20.0%`, `-2.29%`）& `absorb_supp_ABOVE_BOTH_LONG`（D+10 `35.1%`）**：高位双均线上的长下影不是托盘，是主力震荡派发——**反向升级为多单减仓/止盈预警**。
2. **`boll_lo_reclaim_vol_ge_1.3x_LONG`（N=72，Q4 仅 `20.0%`）**：放量破下轨收回抄底是下跌中继飞刀，永久禁用。
3. **`bull_engulf_all_LONG`（N=163，D+10 `40.0%`, `-1.67%`）**：全周期负期望，永久废弃。
4. **`PEER_SPILLOVER_UP_LONG`（N=29，D+5 `41.4%`, `-1.75%`）**：仅靠同业利好蹭热度拉升大概率回吐，严禁追涨。
5. **`4h_ma20_up_counter_d1_BELOW_BOTH_LONG`（N=80，+24h `36.2%`）**：逆日线空头做 4H 突破胜率比顺势低 20 个百分点以上，硬拦截。
6. **`SELL_THE_NEWS_CLIMAX_SHORT`（N=37，D+1 空 `59.5%` → D+10 `46.9%`，MAE `-10.0%`）**：**只做“拦截追多 + 已有盈利多单立刻止盈”信号，严禁作为死空开仓触发**（防二次逼空，如 `2026-11-02 TEM`、`2026-12-18 ANT`）。

---

## 二、四大资产类别差异化参数与止损 / 止盈 MAE 校准

基于第五部分真实板块 MAE 分层（`GOLD` 极低波 vs `AI_HARDWARE` / `HIGH_BETA_GROWTH` 极高波），建议彻底告别“全标的统一止损倍数”：

| 资产板块 | 代表标的 | 实证空头 D+5 / D+10 MAE | 推荐合约杠杆上限 | 1D 波段止损缓冲 (`sl_mult`) | 止盈与持仓周期策略 | 核心禁忌 |
|---|---|---:|---:|---|---|---|
| **`GOLD`** | `XAUUSDT` | `-1.5%` / `-1.9%` | `2.0x` | `0.8 * atr14_1d`（约 `1.6%–2.2%`） | **D+3~D+5 主动止盈**（D+10 胜率回落至 `52%`）；TP1 `1.2x ATR14_1D` 减半，TP2 `2.0x` | 不恋战超长波段 |
| **`CLOUD_GIANTS`** | `GOOGL`, `ANT` | `-2.9%` / `-4.3%` | `1.5x`（云信用 RED 时 `1.0x`） | `1.0 * atr14_1d`（约 `3.0%–3.8%`） | **D+3~D+5 为主**（D+10 空胜率降至 `39.4%`）；TP1 设在 `1.5x ATR14_1D` 或 `4H/1D MA60` 前 `0.5%–1.0%` | 禁无形态纯追空，须配红柱缩窄/反抽 MA20/倒锤子 |
| **`AI_HARDWARE`** | `NVDA`, `ZHONGJI`, `SNDK` | `-5.3%` / `-7.7%` | `1.5x`（云信用 RED 时 `1.0x`） | `1.0–1.2 * atr14_1d`（约 `5.5%–6.5%`） | **唯一适合持仓至 D+5~D+10 的空头板块**（Q4 胜率 `63.6%`，D+10 中位 `-3.03%`）；TP1 `1.5x ATR14_1D` 减 40%，余仓按 `1D MA20` 追踪 | 严禁窄止损与高杠杆（防 D+1~D+3 `-4%` 反抽洗盘） |
| **`HIGH_BETA_GROWTH`** | `SPCX`, `TEM`, `UNITREE` | **`-7.5%` / `-10.9%`** | **`1.0x`**（预算再打 `0.5x`） | `max(1.2 * atr14_1d, 倒锤子高点 + 0.5%)` | 仅做两类：① 顺势 `TRUE_NEWS_BREAKOUT` / `SQUEEZE_BREAK_UP`（或走现货）；② 放量倒锤子确认空且 **D+3~D+5 见好就收** | **严禁双均线下无形态追空**（D+5 空胜率仅 `39.4%`，逼空 MAE 高达 `-10.9%`） |

---

## 三、V3.6 代码固化硬阈值建议

### 1. `strategy_policy.json`
```json
{
  "version": "v3.6",
  "volume_thresholds": {
    "low_vol_distorted_max": 0.40,
    "breakout_min_vol_ratio": 1.30,
    "inv_hammer_min_vol_ratio": 1.30,
    "inv_hammer_min_upper_wick": 0.50
  },
  "bollinger_thresholds": {
    "squeeze_bw_percentile_max": 0.20,
    "double_lower_out_block_long_hours": 24
  },
  "macro_regime_compass": {
    "us10y_tight_threshold": 4.50,
    "vix_panic_long_threshold": 20.0,
    "rsi_oversold_spot_threshold": 30.0
  },
  "news_synergy": {
    "max_news_age_hours": 72,
    "true_news_breakout_min_ret_pct": 2.0,
    "true_news_breakout_max_upper_wick": 0.30,
    "climax_single_day_chase_block_pct": 12.0
  },
  "bucket_risk_profiles": {
    "GOLD": { "max_leverage": 2.0, "sl_atr_1d_mult": 0.8, "budget_mult": 1.0, "naked_below_both_short_allowed": true },
    "CLOUD_GIANTS": { "max_leverage": 1.5, "sl_atr_1d_mult": 1.0, "budget_mult": 0.85, "naked_below_both_short_allowed": false },
    "AI_HARDWARE": { "max_leverage": 1.5, "sl_atr_1d_mult": 1.1, "budget_mult": 0.85, "naked_below_both_short_allowed": true },
    "HIGH_BETA_GROWTH": { "max_leverage": 1.0, "sl_atr_1d_mult": 1.2, "budget_mult": 0.5, "naked_below_both_short_allowed": false }
  },
  "blacklisted_patterns": [
    "long_lower_ABOVE_BOTH_LONG",
    "boll_lo_reclaim_vol_ge_1.3x_LONG",
    "bull_engulf_all_LONG",
    "PEER_SPILLOVER_UP_LONG",
    "4h_ma20_up_counter_d1_BELOW_BOTH_LONG"
  ]
}
```

### 2. `structure_watcher.py`
- **极缩量失真标记**：`vol_ratio_1d < 0.40` 或 `vol_ratio_4h < 0.40` 时，附加 `LOW_VOL_DISTORTED`，降低单 K 线反转形态权重（注意：`strict_upper_vol_lt_0.4x` D+5 空 `58.7%` 仅作缩量滞涨参考，不独立开仓）。
- **真突破与收口爆发标记**：`bb_width_pct_rank <= 0.20` 且 `close > bb_upper` 且 `vol_ratio_1d >= 1.30` → 标 `SQUEEZE_BREAK_UP`（高优看多，自动附带 `D+3~D+5` 止盈窗口提示）。
- **高位派发反向预警**：`ma_regime == "ABOVE_BOTH"` 且 `lower_wick_ratio_1d >= 0.40` → 标 `HIGH_LOWER_WICK_DISTRIB`（禁止追多，触发已有合约多单减仓提醒）。
- **4H 顺/逆大势硬过滤**：`d1_ma_regime == "BELOW_BOTH"` 时，拦截一切 `4h_ma20_cross_up` 多头信号（标 `COUNTER_TREND_4H_BLOCKED`）；`d1_ma_regime == "BELOW_BOTH"` 且 `4h_ma20_cross_dn` 放量 `>=1.3x` → 标 `ALIGNED_4H_BREAKDOWN_SHORT`。
- **双下轨外惯性标记**：`1D close < bb_lower` 且 `4H close < bb_lower` → 无条件标 `DOUBLE_LOWER_OUT_NO_CATCH`（24h 内硬禁合约抄底多单）；仅当 `us10y >= 4.5` 或 `cloud_credit != "GREEN"` 时，允许标 `DOUBLE_LOWER_INERTIA_SHORT`。

### 3. `worker.py`（消息面协同）
- **`TRUE_NEWS_BREAKOUT_LONG`**：必须同时满足 5 项：`direct_entity_hit == True` + `published_age_hours <= 72` + `vol_ratio_1d >= 1.30` + `ret_1d >= 2.0%` + `upper_wick_1d < 0.30` + `close > ma20_1d`。
- **`SELL_THE_NEWS_CLIMAX`**：利好当日放量 `>=1.3x` 且 `upper_wick_1d >= 0.40`（或单日涨幅 `>=12%` 后收长上影）→ 仅触发 **`BLOCK_CHASE_LONG` + `TAKE_PROFIT_ALERT`**，不直接生成合约做空指令。
- **`PRICED_IN_EVENT_SHORT`**：纳入指数/IPO/解禁/预期落地关键词，叠加 `us10y >= 4.5` 或 `cloud_credit != "GREEN"` 方可输出做空信号；否则仅降级为 `BLOCK_CHASE_LONG`。
- **`PEER_SPILLOVER_UP`**：非标的本体直接利好（仅同业带动）一律标 `PEER_SPILLOVER_BLOCKED`，禁止触发 `catalyst_pilot`。

### 4. `desk_risk.py`
- **板块级差异化校验**：按 `bucket_risk_profiles` 强制校验杠杆上限与 `swing_min_sl_buffer = max(sl_atr_1d_mult * atr14_1d, 1.5 * atr14_1h + 0.2%)`；若 `HIGH_BETA_GROWTH` 或 `CLOUD_GIANTS` 在 `BELOW_BOTH` 下无高胜率形态（倒锤子 / `macd_bull_shrinking` / `rally_ma20_bear` / `boll_up_reclaim`）却发合约空单，直接 VETO。
- **高利率低波“温水煮青蛙”门控**：当 `us10y >= 4.50` 且 `vix < 20.0` 时（Q4 做多胜率仅 `27.2%`），合约端所有非 `TRUE_NEWS_BREAKOUT` / 非 `SQUEEZE_BREAK_UP` 的多单预算强制 `x0.5` 且必须在 `ABOVE_BOTH` 方可放行。
- **信号通道标签强制分离**：每条规则输出 `channel: "FUTURES" | "SPOT_ONLY" | "EXIT_ALERT_ONLY"`，`vix >= 20` 与 `rsi <= 30` 极端超跌默认路由至 `SPOT_ONLY`（或 `1.0x` 试探），绝不混入高倍合约通道。

---

## 四、云端 61 份裁决补充的 3 条永久实战经验

1. **单日暴涨 `>=12%` 后的“次日追高坟场”律（Post-Climax Chase Ban）**
   - 结合 40 大拐点案例库（`2026-06-15 SPCX +18.7%` → D+10 `-23.2%`；`2026-11-11 ZHONGJI +17.4%` → D+5 `-23.5%`；`2026-11-23 NVDA +21.9%` → D+5 `-10.3%`；`2026-12-03 SNDK +21.6%` → D+5 `-17.6%`），**只要单日涨幅 `>=12%` 且处于 `BETWEEN/BELOW_BOTH` 或 `RSI >= 75`，永久禁止追多**；若想反手做空，也必须等 D+1 出现滞涨/红柱缩窄/4H 破位，避免当日硬顶被二次拉爆。
2. **“美债 10Y = 4.5% × VIX = 20” 双阈值宏观罗盘**
   - 表五实证极具决定性：`us10y < 4.5%` 时多头 D+5 胜率 `57.4%`，`us10y >= 4.5%` 时骤降至 `42.8%`；而 `vix < 20` 在 Q4 的多头胜率仅 **`27.2%`**，真正能赚钱的多头窗口反而是 **`vix >= 20` 恐慌杀出后（D+10 `64.0%`, `+2.90%`）**。写进规律库：**高利率 + 低 VIX 阶段合约端专注顺势空，耐心等 VIX 冲破 20 再给现货与波段多头开绿灯**。
3. **同信号分通道（合约 vs 现货）+ 一手信源强制证伪**
   - `VIX >= 20`、`RSI <= 30`、或强势标的站稳 `1D MA20`（如 `SPCX`）因 MAE 达 `-4.9% ~ -6.7%`，在合约端容易被洗损，但在现货端却是极佳的中长线换仓/建仓点；规律库必须把**现货机会**与**合约信号**彻底分轨。
   - 凡触发 `TRUE_NEWS_BREAKOUT_LONG` 或 `PRICED_IN_EVENT_SHORT` 的核心事件（安全漏洞、监管、业绩、并购），必须以原始 `source_url` 一手信源（SEC/公司公告/高管原话）交叉核验，严防本地摘要发生主体混淆（如 Google Gemini 4 与 Anthropic 圣诞黑客事件）。
