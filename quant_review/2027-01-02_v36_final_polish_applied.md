# V3.6 深度审计收口回执（落实 Gemini `6b6f649` 全部建议）

> 状态：**全部落盘并通过全量测试（`178 passed, 1 warning, 0 failed`）**
> 运行模式：`SHADOW ONLY`（`LIVE_TRADING_ENABLED=false`）

## 一、已落实的 4 项周报与月报 JSON 精修（两份 PDF 均严格 `8/8` 页）
1. **`UNITREEUSDT` 硬止损统一**：`sl_ref` / `stop_brief` / `stop_loss` / `invalidate_if` 全部由 `118.45` 改为 **`119.05`（宽 `8.85U > 8.83U = 1.2×ATR1D 7.36U`）**，周报同步更新。
2. **`SPCXUSDT` 现货与合约严格解耦**：明确“**合约端禁开**（等收口/真利好突破 `>=1.30x`）；**现货自主分批不受合约闸门约束**（删除 `1/5` 前禁挂与必须等 `VIX>=20` 限制）”，仅提示 `1/5` 解禁期波动参考区 `143.80–147.60`。
3. **`GOOGL` vs `ANT` 圣诞攻击精确归因**：`GOOGL` 写明 **Google 官方(12/29)已实锤确认 Gemini 4 Hydrogen/Carbon 代码被窃（FBI 细节待核）**；`ANT` **摘除圣诞安全事件误归因**（注明 CEO Dario Amodei 确认成功拦截未被攻破，真实风险聚焦 `1/5` 解禁 + 58% 算力成本 + 隐私诉讼）。
4. **月报 `unlock_ladder` `YELLOW` 档补齐基准预算**：`基准35U×板块系数（GOLD 35U / AI与CLOUD 30U / HIGH_BETA 17.5U）；<=2笔`。
- 渲染结果：**周报 `8/8` 页（`728,410 bytes`）**、**月报 `8/8` 页（`1,053,713 bytes`）**，已视觉验收无溢出。

## 二、已落实的 4 项 `desk_risk.py` 修复 + `swing_horizon_days: "3-5"`
1. **`strategy_policy.json` & `strategy_policy.py`**：顶层 `swing_horizon_days` 由 `"1-3"` 升级为 **`"3-5"`**，并为四板块补齐 `target_hold_days`（`GOLD/CLOUD_GIANTS/HIGH_BETA_GROWTH: "3-5"`，`AI_HARDWARE: "5-10"`）。
2. **`low_vol_tight_macro` 修复误伤空单 Bug**：不再对全方向 `pos_mult` 无差别 `×0.5`，改为独立输出 `long_macro_budget_mult`（仅对非 `布林收口放量上破` 且非 `TRUE_NEWS_BREAKOUT_PILOT` 的多单施加 `×0.5`，不砍顺势空单预算）。
3. **`单日暴涨禁追高` 精准升硬 `VETO`**：仅当 `BETWEEN/BELOW_BOTH` 或 `RSI>=75` 或 `upper_wick>=0.30`（且非干净 `TRUE_NEWS_BREAKOUT_PILOT` + `RSI<75`）时触发 `POST_CLIMAX_CHASE_VETO`；避免误杀类似 `2026-10-19 UNITREE +14.88%` 的真突破。
4. **`swing_min_sl_buffer` 报错文案对齐**：改为 `max({sl_mult_lbl}x1D_ATR14, 1.5x1H_ATR14+0.2%)`。
5. **`RSI <= 30 → SPOT_ONLY` 防呆补齐**：仅标记 `signal_channel_scope: "LONG_ONLY_SPOT"`，排除拆股污染（`历史价格断层待核`，如 `SNDK 23.48`）。
- 回归测试：`tests/test_v36_empirical_pattern_laws.py` 新增 `test_gemini_6b6f649_final_polish_fixes`，全量 **`178 passed, 1 warning, 0 failed`（9.76s）**。
