# 观澜量化工作流联合复盘与 V3.5 优化落地回执（2027-01-02）

> 双方协同：Antigravity（本地 Quant Workbench 底座） × Gemini 云端（`gemini-chat` Commit `64fe3d0`）
> 测试验收：`pytest D:\quant_workbench\tests -q` → **`171 passed, 0 failed`**（含新增 8 条 V3.5 专项测试）
> 运行模式：`SHADOW ONLY`（`LIVE_TRADING_ENABLED=false`，严禁实盘下单）

## 一、历史数据复盘核心事实（160 批实采 + 61 次云端裁决 + 首份真实胜率）

1. **真实 D1 / D3 / D5 方向胜率闭环（补齐 Binance 正式已收 1d K 线，0 异常）**：
   - `总体 D1`：`3/13`（**23.1%**）｜ `总体 D3`：`4/12`（**33.3%**）｜ `总体 D5`：`4/10`（**40.0%**）
   - 做空 D5 全胜：`XAU空 D5 3/3 (100%)`、`其他空 D5 2/2 (100%)`、`UNITREE空 D3/D5 1/1 (100%)`、`布林刺穿空 D5 2/2 (100%)`
   - 做多 D5 全败：`共振多 D5 0/3`、`GOOGL多 D5 0/2`、`ANT/SPCX/UNITREE/ZHONGJI/布林刺穿多` 均为 `0%`
2. **工作流健康度与误报统计**：
   - `156 / 160`（**97.5%**）批假 `DATA_DEGRADED`（`NVIDIA:STALE 157`、`SEC:STALE 135`、`Fed:STALE 103`、`AWS:STALE 87`）
   - `153 / 160` 批 `XAUUSDT / GLD` 期权未折算单位错位
   - `186` 次 `catalyst_pilot` 伪催化误报（`ANT 55 / ZHONGJI 47 / SPCX 33`）
   - `31` 批 `HYG >24h` 假日静态缓存维持假绿灯
   - Binance `HTTPStatusError` 每标的 `12–18` 次（致连续 5h feed outage）
   - 5 笔历史止损：4 笔死于 `7.0x` 违纪杠杆（`UNITREE` 3 笔 `-20.04%`）、2 笔方向倒挂、1 笔 `1H/1D ATR` 错位 + 幽灵单未清理

## 二、已落地 V3.5 全链路代码优化清单（11 项全部合入并测试通过）

1. **真实胜率自动闭环**（`scripts/backfill_review_closes.py` + `scripts/daily_brief_workflow.py` + `scripts/weekend_digest.py`）：每次 `--prepare` 与周报出稿前自动补写已到期 `D1/D3/D5` 正式收盘价到 `review_v02_closes.jsonl`。
2. **`GLD` 期权单位错位彻底修复**（`apps/ingestion/options_collector.py`）：保存 `underlying_price` / `is_etf_proxy`，按真实比例输出 `spot_scale` 与 `call_wall_spot_equiv / max_pain_spot_equiv / put_wall_spot_equiv`；缺失底层价时返回 `UNIT_UNVERIFIED` 防误报。
3. **1D 拆合股断层清洗 + 双尺度 ATR**（`apps/common/schemas.py` + `apps/executor_qwen/worker.py` + `contracts/tech_snapshot.schema.json`）：同步检测 `>=2.6x` 拆股与 `<=0.4x` 合股断层，记录 `split_clean_since`，仅对断层后干净 K 线计算 `ma20/ma60/boll/atr14`；`desk_risk.py` 采纳 Gemini 校准公式 **`swing_min_sl_buffer = max(0.8 * atr14_1d, 1.5 * atr14_1h + 0.002 * close)`**。
4. **消除假 `DATA_DEGRADED` + Binance 多域名重试**（`apps/ingestion/source_registry.yaml` + `apps/ingestion/news_collector.py` + `apps/common/pipeline.py`）：低频源 `Fed/SEC/NVIDIA` 提至 7 天、`AWS/WSJ/FT` 提至 48h，区分 `QUIET` 与 `ERROR`；拆分 `market_feed_status` 与 `news_feed_status`；`market()` 增加 `fapi → fapi1 → fapi2` 三域名退避重试。
5. **收紧 `catalyst_pilot`**（`apps/risk_engine/desk_risk.py`）：拦截红/灰灯、双下方、云信用 RED（AI 链）、同批次负面新闻、伪催化词（零对话/隐私/泄露等）、超 `72h` 旧闻、以及 `1D/4H` `>=50%` 上影倒锤子冲突（`SELL_THE_NEWS_RISK`）。
6. **云信用假日缓存防呆与 FRED 滞后标注**（`apps/ingestion/cloud_credit_collector.py`）：`HYG` 超过 `36h` 未更新标 `is_holiday_cache: true` 且若原判 `GREEN` 自动降级为 **`YELLOW / CLOUD_HOLIDAY_STALE`**；输出 `etf_trade_date` 与 `fred_lag_days`。
7. **`focus_store.py` 合约/现货分离防呆 + 止损自动清幽灵单**（`apps/common/focus_store.py`）：支持 `position_type: "FUTURES" | "SPOT"`；`FUTURES` 强校验 `leverage <= 2.0`、止损防倒挂与 `48h` 扫损冷静期（`SPOT` 豁免）；`record_stopout_event()` 自动清理 `focus_watchlist.json` 同笔幽灵单。
8. **脏实体黑名单强化**（`apps/common/sector_map.py`）：`ZHONGJI` 排除 `002164/宁波东力/皮革厂`，`NVDA` 排除 `macular degeneration/黄斑变性/眼科/retina`，`SPCX` 排除 `3:1 merger/3:1换股`。
9. **`quant_github_bridge.py` 升级至 `quant_bridge_v2`**（`scripts/quant_github_bridge.py`）：`latest_packet.json` 新增 `data_health`、`review_feedback_compact`、每标的 `swing_structure`（`atr14_1d`/`swing_min_sl_buffer`/`upper_wick_ratio_1d`/`upper_wick_ratio_4h`/`ma_regime`/`split_clean_since`）、`options_items[].spot_equivalent_walls`、新闻 `source_url`/`published_utc`；`pull_and_apply_verdict()` 新增 `closed_positions` 双向自动核销幽灵单。
