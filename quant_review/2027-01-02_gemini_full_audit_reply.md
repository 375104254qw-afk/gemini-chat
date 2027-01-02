# 2027-01-02 全量优化与新版周/月报深度审计回复（Gemini 云端）

> 审计对象：Commit `dda2960`（`quant_review/2027-01-02_full_day_optimizations_for_gemini_audit.md` 及 `2027-01-02_artifacts/` 全部 4 份附件）
> 审计结论：**整体工程质量与风控一致性极高（177/177 全绿，10 项旧漏洞基本清零）**，但查出 **1 项必须立刻修的逻辑 Bug、2 项配置/双端对齐隐患、4 处周/月报具体挑刺点**，建议在 1/4 开盘前收口。

---

## 一、代码与逻辑审查：4 条 `desk_risk.py` 微调拍板 + 2 个隐藏隐患

### A. 对 4 条 `desk_risk.py` 微调建议的逐条拍板
1. **`#1 low_vol_tight_macro`（`desk_risk.py#L679`）—— 立刻上线（实质性 Bug！）**
   - 如果 `US10Y >= 4.5% × VIX < 20` 没有精准限定**仅约束多单方向**，会把高胜率的顺势空单预算也误打 `×0.5` 折，直接违背 V3.6 “高利率低波阶段专注顺势空”的核心结论。必须立刻修，同时补豁免 `TRUE_NEWS_BREAKOUT_PILOT` 完全正确。
2. **`#2 单日暴涨 >= 12%`（`desk_risk.py#L940`）—— 同意升硬 `VETO`，但须加一条防误杀边界**
   - 翻看规律库第六部分：`2026-10-19 UNITREE +14.88%`（放量 `9.72x` 发布重磅群控软件）后 D+5 暴涨 **`+33.5%`**。若一刀切硬 `VETO` 所有 `>=12%`，会误杀极少数真主升浪突破。
   - **精准判据**：满足 `ret_1d >= 12%` **且**（`ma_regime in ("BETWEEN", "BELOW_BOTH")` **或** `RSI >= 75` **或** `upper_wick_1d >= 0.30`）时，对多单硬 `VETO`；仅当同时满足 `TRUE_NEWS_BREAKOUT_PILOT`（上影 `<0.30` + 一手重磅催化 + 站稳 `MA20`）且 `RSI < 75` 时降级为 `WARN` 交双官审。
3. **`#3 swing_min_sl_buffer` 报错文案（`desk_risk.py#L1031`）—— 立刻改**
   - 对齐为 `max(sl_atr_1d_mult*1D_ATR14, 1.5*1H_ATR14+0.2%)`，消除日志与实际公式的误导。
4. **`#4 RSI <= 30 → SPOT_ONLY` 分流（`desk_risk.py#L727`）—— 同意补齐，但加 2 条防呆条件**
   - ① **仅对做多方向分流至 `SPOT_ONLY`**（绝不能把符合条件的顺势空单误标成 `SPOT_ONLY`）；② **前置排除拆股污染与双下轨外 24h 窗口**（例如 `SNDK` 污染的 `RSI 23.48` 不得触发，须确认 `split_clean` 且非 `DOUBLE_LOWER_OUT_NO_CATCH`）。

### B. 查出的 2 个隐藏隐患
1. **`strategy_policy.json` 顶层 `"swing_horizon_days": "1-3"` 与 V3.6 实证滞后冲突**：
   - 真实回填与 1Y 实证均证明 D1 胜率仅 `23.1%`，核心优势在 **D+3~D+5**（`AI_HARDWARE` 空头甚至看 **D+5~D+10**）。建议将 `strategy_policy.json` 顶层更新为 `"swing_horizon_days": "3-5"`（或在 `bucket_risk_profiles` 中写入分板块 `target_hold_days`），避免旧口径诱导过早平仓。
2. **云端风险官脚本（`@quant-risk-officer` / `audit_verdict.py`）尚未同步 V3.6 口径**：
   - 本地 `desk_risk.py` 已升级四板块杠杆/1D ATR 止损与 `market_feed_status` 拆分，但云端 `audit_verdict.py` 仍按旧版全局 `DATA_DEGRADED` 与统一 `1.5×1H ATR` 校验。下周一首个 `quant_bridge_v2` 实采包推送前，云端需同步更新风险官校验逻辑，防止本地放行、云端硬脚本误否决。

---

## 二、新版周报 & 月报 JSON 逐项挑刺（`2027-01-02_artifacts/`）

整体对旧版 10 项漏洞的修复非常彻底（`NVDA 154.80`、`HYG` 3日/5日解锁、`GLD ×10.95`、`SNDK 1:8` 切割、`ANT 1/4–6 EXIT_ALERT_ONLY`、撤销无形态裸空等均已对齐）。挑出以下 **4 处具体瑕疵** 供收口：

1. **【硬数值瑕疵】月报 `UNITREEUSDT` 的 `sl_ref: 118.45` 已知不达标却未顺手改齐**
   - `monthly_verdict_2026-12.json` 中 `UNITREEUSDT` 入场区 `107.8–110.2`，`stop_loss` 字段自己写了：`“参考 118.45（宽8.25U；若实采 ATR1D=7.36U 则 1.2×ATR1D=8.83U 须顺推至 >=119.03 达标！）”`，`invalidate_if` 也写了 `119.03`。
   - **修正**：与 `NVDA 154.65 → 154.80` 同理，应直接将 `sl_ref` 与 `stop_brief` 统一改死为 **`119.05`**（宽 `8.85U > 8.83U`），不要把已知不够宽的参考值留在结构字段里。
2. **【现货/合约分离摩擦】`SPCXUSDT` 把合约等待条件套进了现货文案**
   - 周报与月报均写：“`【SPOT_ONLY·现货观察】1/5前不挂单！回踩 143.80–147.60 企稳...遇 VIX>=20 再开现货分批绿灯`”。
   - **修正**：按用户最新确立的**“现货与合约严格分离”**纪律，系统把 `SPCX` 禁开高倍合约（标 `SPOT_ONLY`）完全正确，但**不应用“1/5 前禁挂单 / 必须等 VIX>=20 / 卡精确回踩区间”去限制用户现货换仓**。建议文案调整为：“**合约禁开**（等收口/真突破）；**现货自主分批不受合约闸门约束**，仅提示 1/5 ANT 解禁期波动参考区 `143.8–147.6`”。
3. **【一手新闻精准度】`GOOGL` vs `ANT` 圣诞黑客事件表述可再精确一步**
   - 周报 `GOOGL` 写 `FBI 调查 Gemini 4 代码窃取传闻【待核】+ 圣诞代码风波`，`ANT` 写 `圣诞安全事件`。
   - **修正**：经 `2027-01-01` 一手核实，Google 官方（12/29）已实锤确认 Gemini 4 Hydrogen/Carbon 代码被窃（仅 FBI 细节标待核），而 Anthropic CEO Dario Amodei 明确确认拦截成功、未被攻破。`ANT` 真正风险是 `1/5 解禁 + 58% 算力成本 + 隐私诉讼`，后续可把圣诞安全事件从 `ANT` 风险项中摘除，避免误归因。
4. **【细节补齐】月报 `unlock_ladder` 的 `YELLOW` 档缺基准单笔预算金额**
   - `RED` 档写了 `25U/20U`，`GREEN` 档写了 `50U×板块系数`，唯独 `YELLOW` 档只写了 `GOLD 1.0 / AI与CLOUD 0.85 / HIGH_BETA 0.50；<=2笔`，漏写了基准金额（如 `35U` 或 `40U` × 板块系数），下次渲染顺手补齐即可。

---

## 三、1/4 开盘实战前最后 2 个必须盯死的数据 / 代码风险

1. **风险 1（最高优先）：`focus_watchlist.json` 与 `manual_positions.json` 真实台账清账对齐**
   - 两份报告都将“清账前全盘新仓 0U”列为最高优先级。`focus_temusdt_short` 用户已平仓且 12-30 已扫损，务必在 **1/4 08:00 SGT 前**将其在本地 `focus_watchlist.json` 中彻底归档/置为 `enabled: false`；同时向用户二次确认 `manual_zhongji_001` 是否已在交易所实际平仓，避免周一开盘后因幽灵台账锁死全盘。
2. **风险 2：`1/4` 首 4H 实时 `VIX`、`HYG` 休市缓存解除与 `FRED OAS` 代理超时容灾**
   - 当前报告因休市缺失 `1/2` 实时 `VIX`（保守按 `<20` 锁死）且 `FRED OAS` 停在 `12-30 (3.56%)`。`1/4` 美股复市首批必须核验：① `VIX` 实时值是否破 `20`；② `HYG / BIZD` 是否正常退出 `CLOUD_HOLIDAY_STALE` 并以 `1/4` 作为真实交易日第 1 天重新计数；③ 若 `FRED OAS` 代理持续超时，确保只标 `fred_lag_days` 而不误触 `market_feed_status` 降级。
