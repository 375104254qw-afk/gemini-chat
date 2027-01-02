from datetime import datetime, timezone

from apps.executor_qwen.worker import compute_tf_features
from apps.ingestion.structure_watcher import detect_structural_changes
from apps.risk_engine.desk_risk import _V36_BEAR_CONFIRM_FLAGS, _V36_EMPIRICAL_FLAGS, review_verdict_by_risk_officer


def _mk_rows(ohlcv_list: list[tuple[float, float, float, float, float]]) -> list[list]:
    """Build closed Binance-style kline rows ending just before now."""
    base_ms = 1_790_000_000_000
    day_ms = 86_400_000
    rows = []
    for i, (o, h, l, c, v) in enumerate(ohlcv_list):
        ts = base_ms + i * day_ms
        rows.append([ts, str(o), str(h), str(l), str(c), str(v), ts + day_ms - 1])
    return rows


def test_worker_flags_boll_up_reclaim_and_bull_engulf():
    now_t = datetime.fromtimestamp((1_790_000_000_000 + 35 * 86_400_000) / 1000.0, tz=timezone.utc)
    # Normal oscillation so Bollinger band width is ~4 (98..102), then bullish engulf + high-vol upper pierce & reclaim
    bars = [(100.0 + (1.5 if i % 2 == 0 else -1.5), 102.0, 98.0, 100.0 + (1.5 if i % 2 == 0 else -1.5), 100.0) for i in range(25)]
    bars.append((101.0, 101.2, 99.6, 99.8, 100.0))  # prev bearish
    bars.append((99.7, 105.0, 99.6, 101.2, 200.0))  # bull engulf + pierced upper (~103.0) and closed back below
    feat = compute_tf_features(_mk_rows(bars), now_t)
    assert feat is not None
    assert "阳包阴" in feat.flags
    assert "放量越上轨收回" in feat.flags


def test_worker_flags_boll_lo_reclaim_trap():
    now_t = datetime.fromtimestamp((1_790_000_000_000 + 35 * 86_400_000) / 1000.0, tz=timezone.utc)
    bars = [(100.0 + (1.5 if i % 2 == 0 else -1.5), 102.0, 98.0, 100.0 + (1.5 if i % 2 == 0 else -1.5), 100.0) for i in range(25)]
    bars.append((100.0, 100.5, 93.0, 99.5, 220.0))  # pierced lower (~96.5) on high vol and reclaimed
    feat = compute_tf_features(_mk_rows(bars), now_t)
    assert feat is not None
    assert "放量破下轨收回" in feat.flags


def test_structure_watcher_emits_macd_shrinking_and_blacklisted_trap():
    prev_ev = {
        "macro": {"items": {}, "regime": {"regime_code": "NEUTRAL"}},
        "tech": [{
            "snapshot": {
                "symbol": "NVDAUSDT",
                "close": 133.0,
                "oi_pct": 0.1,
                "mtf": {"1d": {"volume_ratio": 1.4, "flags": ["MA20下", "MA60下"]}},
            }
        }],
    }
    curr_ev = {
        "macro": {"items": {}, "regime": {"regime_code": "NEUTRAL"}},
        "tech": [{
            "snapshot": {
                "symbol": "NVDAUSDT",
                "close": 132.0,
                "oi_pct": 0.2,
                "mtf": {
                    "1d": {
                        "volume_ratio": 1.5,
                        "flags": ["MA20下", "MA60下", "多头动能衰减", "放量破下轨收回", "放量越上轨收回"],
                    }
                },
            }
        }],
    }
    res = detect_structural_changes(curr_ev, prev_ev)
    codes = {a["code"]: a["severity"] for a in res.get("changes", [])}
    assert codes.get("MACD_BULL_SHRINKING_SHORT") == "HIGH"
    assert codes.get("BOLL_UP_RECLAIM_SHORT") == "HIGH"
    assert codes.get("BLACKLISTED_TRAP_BLOCKED") == "LOW"


def test_desk_risk_flags_and_blacklisted_trap_warning():
    assert "放量越上轨收回" in _V36_BEAR_CONFIRM_FLAGS
    assert "放量破下轨收回" in _V36_EMPIRICAL_FLAGS
    assert "阳包阴" in _V36_EMPIRICAL_FLAGS

    verdict = {
        "symbols": {
            "NVDAUSDT": {
                "rank": 1,
                "direction": "偏多",
                "entry_zone": "130.0-132.0",
                "stop_loss": "124.0",
                "targets": ["140.0"],
                "leverage": 1.0,
            }
        }
    }
    ra = {
        "account_ok": True,
        "summary_counts": {"GRAY": 0, "RED": 0, "YELLOW": 1, "GREEN": 0},
        "symbols": {
            "NVDAUSDT": {
                "rating": "YELLOW",
                "allow_new_entries": True,
                "block_new_longs": False,
                "atr14": 2.5,
                "max_leverage": 1.0,
                "risk_budget_usdt": 25.0,
                "effective_risk_budget_usdt": 25.0,
                "asset_bucket": "AI_HARDWARE",
                "empirical_flags": ["放量破下轨收回"],
            }
        },
    }
    signoff = review_verdict_by_risk_officer(verdict, {"tech": []}, ra)
    w_codes = {w["code"] for w in signoff["warnings"]}
    assert "BLACKLISTED_TRAP_LONG_WARN" in w_codes
