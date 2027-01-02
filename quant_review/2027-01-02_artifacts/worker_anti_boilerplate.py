import re, statistics, math
from decimal import Decimal
from datetime import datetime
from apps.common.schemas import InfoBrief, TechSnapshot, TimeframeFeatures
from apps.common.market_calendar import UTC, utc
from apps.common.config import SYMBOLS
from .ollama_client import ask


def has_cjk(text: str | None) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", str(text or "")))


def is_mostly_chinese(text: str | None) -> bool:
    s = str(text or "").strip()
    if not s:
        return False
    cjk = len(re.findall(r"[\u4e00-\u9fff]", s))
    lat = len(re.findall(r"[A-Za-z]", s))
    return cjk >= 6 and (lat == 0 or cjk >= lat * 0.35)


# --- Geopolitics/war anti-boilerplate gate (Gemini ca39a71 audit, 2027-01-02) ---
_BREAKING_RAW_SOURCES = frozenset({"Breaking_War_Macro", "Breaking_CN_Geopolitics", "Geopolitics"})
_CONFLICT_EVENT_RE = re.compile(
    r"(空袭|打击|轰炸|MOAB|炸弹之母|导弹|反击|断网|封锁|开战|交火|爆炸|击沉|核设施|刺杀|"
    r"airstrike|strike|missile|bomb|retaliat|\bwar\b|blackout|blockade)",
    re.I,
)
_PEACE_BOILERPLATE_RE = re.compile(
    r"(缓解|缓和|降温|趋稳|和平解决|积极进展|利好和平|有助于稳定|降低[^。]{0,12}风险|强化[^。]{0,8}安全|"
    r"长期利好|de-escalat|ease tension|peaceful)",
    re.I,
)
_GENERIC_BOILERPLATE_RE = re.compile(
    r"(此举标志着[^。]*有助于|此举旨在强化|此举若落实|可能影响全球[^。]{0,6}供应链|突显了全球供应链|"
    r"体现[^。]{0,8}韧性|值得市场高度关注|为相关[^。]*带来长期利好)"
)


def _is_conflict_peace_contradiction(text_for_conflict: str, summary: str) -> bool:
    return bool(_CONFLICT_EVENT_RE.search(text_for_conflict or "")) and bool(_PEACE_BOILERPLATE_RE.search(summary or ""))


def sanitize_news_summary(title: str, summary: str, source: str = "", title_zh: str = "") -> tuple[str, bool, str | None]:
    """Return (clean_summary, rejected, reason).

    Rule 1 RAW_HEADLINE_FIRST: Breaking_*/Geopolitics sources keep the raw headline (no opinion polish).
    Rule 2 conflict x peace-boilerplate mutual exclusion -> SUMMARY_HALLUCINATION_REJECTED.
    Rule 3 over-long / generic boilerplate on breaking sources -> fall back to headline.
    """
    title = str(title or "").strip()
    summary = str(summary or "").strip()
    tz = str(title_zh or "").strip()
    clean_tz = tz if (tz and has_cjk(tz) and not _is_conflict_peace_contradiction(title + " " + tz, tz)) else ""
    fallback = title if has_cjk(title) else (clean_tz or title)

    if _is_conflict_peace_contradiction(title + " " + summary, summary):
        return fallback, True, "SUMMARY_HALLUCINATION_REJECTED"
    if source in _BREAKING_RAW_SOURCES:
        too_long = len(summary) > 120 and len(summary) > 1.8 * max(len(title), 1)
        if too_long or _GENERIC_BOILERPLATE_RE.search(summary):
            return fallback, True, "RAW_HEADLINE_FIRST"
    return summary, False, None


def strip_rendered_conflict_boilerplate(summary: str) -> str:
    """Strip peace/generic boilerplate sentences from already-stored conflict news summaries."""
    s = str(summary or "").strip()
    if not s or not _CONFLICT_EVENT_RE.search(s):
        return s
    if not (_PEACE_BOILERPLATE_RE.search(s) or _GENERIC_BOILERPLATE_RE.search(s)):
        return s
    parts = [p for p in re.split(r"(?<=。)", s) if p.strip()]
    if not parts:
        return s
    kept = [parts[0].strip()]
    for p in parts[1:]:
        if _PEACE_BOILERPLATE_RE.search(p) or _GENERIC_BOILERPLATE_RE.search(p):
            continue
        kept.append(p.strip())
    first = kept[0]
    if _PEACE_BOILERPLATE_RE.search(first) or _GENERIC_BOILERPLATE_RE.search(first):
        # Cut the first sentence at the boilerplate clause, keep the factual lead.
        m = _PEACE_BOILERPLATE_RE.search(first) or _GENERIC_BOILERPLATE_RE.search(first)
        head = re.split(r"[，,；;]", first[: m.start()])
        head_txt = "，".join(h for h in head[:-1] if h.strip()) if len(head) > 1 else first[: m.start()]
        first = (head_txt.strip("，,；; ") or first[: m.start()].strip()) + "。"
        kept[0] = first
    return "".join(kept)


def translate_news_zh(title: str, snippet: str = "", mock: bool = False) -> dict:
    """Translate English news title & snippet into pure Simplified Chinese via local Ollama."""
    if mock:
        return {"title_zh": title, "summary_zh": title}

    def validate(obj):
        tz = str(obj.get("title_zh") or "").strip()
        sz = str(obj.get("summary_zh") or "").strip()
        if not tz or not sz or not has_cjk(tz) or not has_cjk(sz):
            raise ValueError("must_be_chinese")
        return {"title_zh": tz[:180], "summary_zh": sz[:480]}

    return ask(
        "你是专业财经翻译官。请把下方英文新闻标题与摘录完整翻译并提炼为纯简体中文（专有名词如公司/模型/代码可保留缩写，禁止保留整句英文，严禁编造原文未提及的事实；若含否定/传闻/质疑必须如实保留）。"
        '仅返回 JSON：{"title_zh":"简洁中文标题","summary_zh":"100-200字纯中文核心要点"}。',
        {"title": title, "snippet": (snippet or "")[:900]},
        validate,
    )


def summarize_news(row, mock=False, timeout=20):
    title = row["title"]

    def validate(obj):
        if (
            not isinstance(obj.get("summary"), str)
            or not obj["summary"].strip()
            or type(obj.get("material")) != bool
            or type(obj.get("rumor")) != bool
            or not isinstance(obj.get("symbols"), list)
        ):
            raise ValueError("format")
        if not has_cjk(obj["summary"]):
            raise ValueError("summary_must_be_chinese")
        return obj

    payload_for_llm = {
        "source": row.get("source"),
        "tier": row.get("tier"),
        "category": row.get("category", "company"),
        "title": title,
        "snippet": (row.get("snippet") or "")[:900],
        "excerpt": (row.get("excerpt") or "")[:900],
    }
    prompt_txt = (
        "你必须使用纯简体中文输出（专有名词如公司/代码可保留缩写，严禁输出整句英文）。只按【主体+动作+关键数字】陈述事实，"
        "严禁输出“有助于缓解/降低风险/强化安全/可能影响全球供应链/体现韧性/值得关注/长期利好”等评论或外交套话；"
        "军事打击、导弹、空袭等冲突事件严禁描述为缓和或利好。基于标题与正文摘录(snippet/excerpt)写出简洁中文标题(title_zh)与100-220字纯简体中文核心要点(summary，含关键数字、行业/同行背景或地缘影响，严禁编造原文未提及的事实；若原文含传闻、否定或未证实表述，必须在中文里如实保留否定/传闻含义），并提取直接相关合约，仅限 "
        + ",".join(SYMBOLS)
        + '。同时输出催化分级 catalyst_grade("T1"|"T2"|"T3"，仅官方/SEC/Fed/一线财媒证实的重大事件可标T1，未核传闻强制T3)、is_priced_in(提前预告的指数纳入/常规解禁标true，突发突破/超预期财报/突袭政策标false)、event_type("PRODUCT_LAUNCH"|"EARNINGS"|"POLICY"|"INDEX_INCLUSION"|"MACRO"|"RUMOR")。返回 {"title_zh":"中文标题","summary":"100-220字纯中文要点","material":false,"rumor":false,"symbols":[],"catalyst_grade":"T3","is_priced_in":true,"event_type":"RUMOR"}。'
    )
    src_name = str(row.get("source") or "")
    if mock:
        obj = {"title_zh": title, "summary": title, "material": True, "rumor": False, "symbols": ["NVDAUSDT"]}
    elif src_name in _BREAKING_RAW_SOURCES and has_cjk(title):
        # RAW_HEADLINE_FIRST: no LLM opinion polish for breaking war/geopolitics feeds.
        obj = {"title_zh": title, "summary": title, "material": False, "rumor": False, "symbols": []}
    else:
        try:
            obj = ask(prompt_txt, payload_for_llm, validate, timeout=timeout)
        except TypeError as exc:
            if "timeout" in str(exc):
                obj = ask(prompt_txt, payload_for_llm, validate)
            else:
                raise
    if isinstance(obj.get("title_zh"), str) and has_cjk(obj["title_zh"]):
        row["title_zh"] = obj["title_zh"].strip()[:180]
    if not mock:
        clean_sum, rejected, reason = sanitize_news_summary(title, obj["summary"], src_name, row.get("title_zh", ""))
        if rejected:
            print(f"[worker] {reason}: source={src_name} title={title[:60]!r}")
            obj["summary"] = clean_sum
    rumor = bool(re.search(r"传闻|据传|网传|未经证实|rumou?r|unconfirmed", title, re.I))
    uncertain = (
        rumor
        or (obj["rumor"] and row["tier"] != "T1")
        or bool(
            re.search(
                r"\b(no|not|never|denies|denied|without|false|unverified|unconfirmed)\b|未确认|尚未|否认|否認|辟谣|不实|未经|未證實|未证实|未獲|没有|並未|并未",
                title,
                re.I,
            )
        )
    )
    if uncertain:
        obj["material"] = False
        if has_cjk(obj["summary"]):
            if not re.search(r"传闻|待核|未证实|尚未|否认|辟谣|不实|未确认", obj["summary"]):
                obj["summary"] = "【待核】" + obj["summary"].strip()
        else:
            obj["summary"] = title
    status = (
        "RUMOR"
        if rumor
        else ("CONFIRMED" if row["tier"] == "T1" and not uncertain else "UNVERIFIED")
    )
    # An unrelated institution-specific enforcement item is not a systemic event.
    systemic = bool(
        re.search(
            r"federal funds|monetary policy|FOMC statement|systemic risk|interest rate decision|emergency lending|market.wide|trading halt",
            title,
            re.I,
        )
    )
    catalyst = bool(
        re.search(
            r"earnings|acquisition|merger|outage|recall|suspension|bankrupt|restatement|breach|delist|财报|停牌|收购|退市",
            title,
            re.I,
        )
    )
    obj["material"] = obj["material"] and (
        (bool(match_symbols(title)) and catalyst)
        or (row["source"] in ("Fed", "SEC") and systemic)
    )
    brief_keys = ("source_hash", "source", "url", "tier", "ttl", "at")
    raw_cg = str(obj.get("catalyst_grade") or row.get("tier") or "T3").upper()
    if raw_cg not in ("T1", "T2", "T3") or uncertain or status == "RUMOR":
        raw_cg = "T3"
    raw_ev = str(obj.get("event_type") or "").upper()
    if raw_ev not in ("PRODUCT_LAUNCH", "EARNINGS", "POLICY", "INDEX_INCLUSION", "MACRO", "RUMOR"):
        if re.search(r"纳入|inclusion|rebalanc|解禁|unlock", title, re.I):
            raw_ev = "INDEX_INCLUSION"
        elif re.search(r"earnings|财报|营收", title, re.I):
            raw_ev = "EARNINGS"
        elif re.search(r"launch|release|发布|上线|推出", title, re.I):
            raw_ev = "PRODUCT_LAUNCH"
        elif re.search(r"policy|sec|fed|fomc|bill|政策|法案|监管", title, re.I):
            raw_ev = "POLICY"
        elif uncertain or status == "RUMOR":
            raw_ev = "RUMOR"
        else:
            raw_ev = "MACRO"
    raw_priced_in = obj.get("is_priced_in")
    if type(raw_priced_in) is not bool:
        raw_priced_in = (raw_ev in ("INDEX_INCLUSION", "RUMOR")) or uncertain
    if raw_ev == "INDEX_INCLUSION":
        raw_priced_in = True
    from apps.common.sector_map import match_entity_tiers

    direct_syms, peer_syms = match_entity_tiers(title)
    return InfoBrief(
        **{k: row[k] for k in brief_keys if k in row},
        summary=obj["summary"][:500],
        material=obj["material"]
        and bool(match_symbols(title) or row["source"] in ("Fed", "SEC")),
        symbols=match_symbols(title),
        peer_symbols=peer_syms,
        verification_status=status,
        catalyst_grade=raw_cg,
        is_priced_in=raw_priced_in,
        event_type=raw_ev,
    )


def _ema(values: list[float], period: int) -> float | None:
    if len(values) < period or period <= 0:
        return None
    k = 2.0 / (period + 1.0)
    val = statistics.mean(values[:period])
    for x in values[period:]:
        val = x * k + val * (1.0 - k)
    return round(val, 6)


def compute_weekly_fallback(w_rows: list, t) -> dict | None:
    """Adaptive weekly structure when closed weekly candles < 20 (EMA5/EMA10 + 4W range + time-scaled vol)."""
    t_ms = utc(t).timestamp() * 1000.0
    closed = [r for r in (w_rows or []) if r[6] < t_ms]
    if not closed or len(closed) >= 20:
        return None
    ohlcv = []
    for r in closed:
        o, h, l, c, v = map(float, r[1:6])
        if all(math.isfinite(x) for x in (o, h, l, c, v)) and h >= l > 0 and v >= 0:
            ohlcv.append((o, h, l, c, v))
    if not ohlcv:
        return None
    closes = [x[3] for x in ohlcv]
    last_c = closes[-1]
    w_ema5 = _ema(closes, 5)
    w_ema10 = _ema(closes, 10)
    win4 = ohlcv[-4:]
    w_high_4w = max(x[1] for x in win4)
    w_low_4w = min(x[2] for x in win4)
    span = w_high_4w - w_low_4w
    w_range_pos_4w = round(max(0.0, min(1.0, (last_c - w_low_4w) / span)), 4) if span > 0 else 0.5
    if w_ema5 is not None and w_ema10 is not None:
        if w_ema5 > w_ema10 and last_c >= w_ema5:
            state = "UP_TREND"
        elif w_ema5 < w_ema10 and last_c <= w_ema5:
            state = "DOWN_TREND"
        elif w_range_pos_4w >= 0.7:
            state = "RANGE_TOP"
        else:
            state = "RANGE_BOTTOM"
    else:
        state = "RANGE_TOP" if w_range_pos_4w >= 0.7 else "RANGE_BOTTOM"
    # Time-scaled current week volume vs prior 4W average
    w_vol_ratio = None
    open_bar = next((r for r in reversed(w_rows or []) if r[6] >= t_ms >= r[0]), None)
    prior_vols = [x[4] for x in win4]
    avg_4w = statistics.mean(prior_vols) if prior_vols else 0.0
    if open_bar and avg_4w > 0:
        elapsed = max(1.0, t_ms - float(open_bar[0]))
        total_w = max(elapsed, float(open_bar[6]) - float(open_bar[0]))
        proj_vol = float(open_bar[5]) * (total_w / elapsed)
        w_vol_ratio = round(proj_vol / avg_4w, 3)
    elif len(ohlcv) >= 2:
        prev_avg = statistics.mean([x[4] for x in ohlcv[-5:-1]])
        if prev_avg > 0:
            w_vol_ratio = round(ohlcv[-1][4] / prev_avg, 3)
    return {
        "w_ema5": w_ema5,
        "w_ema10": w_ema10,
        "w_high_4w": round(w_high_4w, 6),
        "w_low_4w": round(w_low_4w, 6),
        "w_range_pos_4w": w_range_pos_4w,
        "w_trend_state": state,
        "w_vol_ratio_vs_4w": w_vol_ratio,
    }


def _ema_series(values: list[float], period: int) -> list[float]:
    if len(values) < period or period <= 0:
        return []
    k = 2.0 / (period + 1.0)
    val = statistics.mean(values[:period])
    out = [val]
    for x in values[period:]:
        val = x * k + val * (1.0 - k)
        out.append(val)
    return out


def _compute_macd_hist_state(closes: list[float]) -> str | None:
    """Compute MACD(12,26,9) histogram momentum direction (universal BULL/BEAR labels)."""
    if len(closes) < 35:
        return None
    k12 = 2.0 / 13.0
    k26 = 2.0 / 27.0
    ema12 = closes[0]
    ema26 = closes[0]
    dif_list = []
    for x in closes:
        ema12 = x * k12 + ema12 * (1.0 - k12)
        ema26 = x * k26 + ema26 * (1.0 - k26)
        dif_list.append(ema12 - ema26)
    if len(dif_list) < 20:
        return None
    k9 = 2.0 / 10.0
    dea = dif_list[0]
    hist_list = []
    for d in dif_list:
        dea = d * k9 + dea * (1.0 - k9)
        hist_list.append(d - dea)
    h_prev, h_curr = hist_list[-2], hist_list[-1]
    if abs(h_curr) < 1e-12:
        return "FLAT"
    if h_curr < 0:
        return "BEAR_SHRINKING" if h_curr > h_prev else "BEAR_EXPANDING"
    return "BULL_EXPANDING" if h_curr > h_prev else "BULL_SHRINKING"


def _bar_geometry(o: float, h: float, l: float, c: float) -> tuple[float, float, float]:
    body_pct = round(((c - o) / o) * 100.0, 2) if o > 0 else 0.0
    span = h - l
    if span <= 0:
        return body_pct, 0.0, 0.0
    up_w = round(max(0.0, min(1.0, (h - max(o, c)) / span)), 3)
    lo_w = round(max(0.0, min(1.0, (min(o, c) - l) / span)), 3)
    return body_pct, lo_w, up_w


def _classify_vp_signals(
    candles: list[dict],
    oi_change_3d_pct: float | None = None,
    macd_hist_state: str | None = None,
) -> list[str]:
    """Deterministic volume-vs-candle signals on recent daily bars."""
    sigs: list[str] = []
    if not candles:
        return sigs
    oi_ok = oi_change_3d_pct is None or oi_change_3d_pct >= -5.0
    recent = candles[-3:]
    for idx, bar in enumerate(recent):
        vr = bar.get("vol_ratio")
        if vr is None:
            continue
        prev = recent[idx - 1] if idx > 0 else (candles[-4] if len(candles) >= 4 else None)
        lo_w = (bar.get("lower_wick_pct") or 0.0) / 100.0
        up_w = (bar.get("upper_wick_pct") or 0.0) / 100.0
        chg = bar.get("chg_pct") or 0.0
        held_low = (prev is None) or (bar["low"] >= prev["low"] * 0.995) or (bar["close"] >= prev["low"])
        # Heavy volume, couldn't smash down: absorption / support
        if vr >= 1.4 and oi_ok and (lo_w >= 0.38 or (chg >= 0.0 and held_low)) and chg > -2.5:
            if "ABSORPTION_SUPPORT" not in sigs:
                sigs.append("ABSORPTION_SUPPORT")
        # Live open bar surging with green hold
        if bar.get("is_open") and vr >= 1.5 and chg >= 0.0:
            if "LIVE_VOL_SURGE_HOLD" not in sigs:
                sigs.append("LIVE_VOL_SURGE_HOLD")
        # Heavy volume stalling upside with long upper wick or weak gain
        if vr >= 1.4 and (up_w >= 0.40 or (0.0 <= chg < 1.5 and up_w >= 0.25)):
            if "VOLUME_CLIMAX_STALL" not in sigs:
                sigs.append("VOLUME_CLIMAX_STALL")
    if macd_hist_state == "BEAR_SHRINKING":
        sigs.append("MACD_MOMENTUM_TURN")
    return sigs


def compute_swing_volume_profile(
    d1_rows: list,
    h1_rows: list,
    t,
    oi_change_3d_pct: float | None = None,
) -> dict | None:
    """Compute 3-5d swing volume/price profile + recent daily OHLCV candles + vp signals."""
    t_ms = utc(t).timestamp() * 1000.0
    closed_d = [r for r in (d1_rows or []) if r[6] < t_ms]
    if len(closed_d) < 5:
        return None
    d_ohlcv = []
    d_raw = []
    for r in closed_d:
        o, h, l, c, v = map(float, r[1:6])
        if all(math.isfinite(x) for x in (o, h, l, c, v)) and h >= l > 0 and v >= 0:
            d_ohlcv.append((o, h, l, c, v))
            d_raw.append((int(r[0]), o, h, l, c, v))
    if len(d_ohlcv) < 5:
        return None
    vols = [x[4] for x in d_ohlcv]
    avg20 = statistics.mean(vols[-20:]) if len(vols) >= 5 else 0.0
    avg5 = statistics.mean(vols[-5:])
    vol_5d_vs_20d = round(avg5 / avg20, 3) if avg20 > 0 else None
    last5 = d_ohlcv[-5:]
    up_vol = sum(x[4] for x in last5 if x[3] >= x[0])
    dn_vol = sum(x[4] for x in last5 if x[3] < x[0])
    up_down_ratio = round(up_vol / dn_vol, 3) if dn_vol > 0 else (9.99 if up_vol > 0 else None)
    v3 = vols[-3:]
    if v3[0] < v3[1] < v3[2]:
        vol_trend_3d = "EXPANDING"
    elif v3[0] > v3[1] > v3[2]:
        vol_trend_3d = "CONTRACTING"
    else:
        vol_trend_3d = "MIXED"
    closed_1h = [r for r in (h1_rows or []) if r[6] < t_ms][-24:]
    roll24_vol = sum(float(r[5]) for r in closed_1h) if closed_1h else 0.0
    rolling_24h_vol_ratio = round(roll24_vol / avg20, 3) if (avg20 > 0 and len(closed_1h) >= 12) else None

    # Build last 5 closed 1d candle summaries + optional live open 1d candle (time-scaled vol_ratio)
    from datetime import timedelta, timezone as _tz
    _sgt = _tz(timedelta(hours=8))
    recent_candles: list[dict] = []
    start_idx = max(0, len(d_raw) - 5)
    for i in range(start_idx, len(d_raw)):
        open_ms, o, h, l, c, v = d_raw[i]
        prior_v = [x[4] for x in d_ohlcv[max(0, i - 20):i]]
        p_avg = statistics.mean(prior_v) if prior_v else 0.0
        vr = round(v / p_avg, 2) if p_avg > 0 else None
        b_pct, lo_w, up_w = _bar_geometry(o, h, l, c)
        dt_lbl = datetime.fromtimestamp(open_ms / 1000.0, tz=_sgt).strftime("%m-%d")
        recent_candles.append({
            "date": dt_lbl,
            "open": round(o, 4),
            "high": round(h, 4),
            "low": round(l, 4),
            "close": round(c, 4),
            "chg_pct": b_pct,
            "vol_ratio": vr,
            "lower_wick_pct": round(lo_w * 100.0, 1),
            "upper_wick_pct": round(up_w * 100.0, 1),
            "is_open": False,
        })
    open_bar = next((r for r in reversed(d1_rows or []) if float(r[0]) <= t_ms <= float(r[6])), None)
    if open_bar and avg20 > 0:
        elapsed = t_ms - float(open_bar[0])
        if elapsed >= 60_000.0:
            o, h, l, c, v = map(float, open_bar[1:6])
            if all(math.isfinite(x) for x in (o, h, l, c, v)) and h >= l > 0 and v >= 0:
                total_ms = max(elapsed, float(open_bar[6]) - float(open_bar[0]))
                proj_v = v * (total_ms / elapsed)
                b_pct, lo_w, up_w = _bar_geometry(o, h, l, c)
                dt_lbl = datetime.fromtimestamp(float(open_bar[0]) / 1000.0, tz=_sgt).strftime("%m-%d")
                recent_candles.append({
                    "date": dt_lbl,
                    "open": round(o, 4),
                    "high": round(h, 4),
                    "low": round(l, 4),
                    "close": round(c, 4),
                    "chg_pct": b_pct,
                    "vol_ratio": round(proj_v / avg20, 2),
                    "lower_wick_pct": round(lo_w * 100.0, 1),
                    "upper_wick_pct": round(up_w * 100.0, 1),
                    "is_open": True,
                })

    macd_state = _compute_macd_hist_state([x[3] for x in d_ohlcv])
    vp_signals = _classify_vp_signals(recent_candles, oi_change_3d_pct=oi_change_3d_pct, macd_hist_state=macd_state)
    return {
        "vol_5d_vs_20d": vol_5d_vs_20d,
        "up_down_vol_ratio_5d": up_down_ratio,
        "vol_trend_3d": vol_trend_3d,
        "oi_change_3d_pct": round(oi_change_3d_pct, 3) if oi_change_3d_pct is not None else None,
        "rolling_24h_vol_ratio": rolling_24h_vol_ratio,
        "recent_candles": recent_candles,
        "vp_signals": vp_signals,
    }


def _classify_volume(ratio):
    if ratio is None:
        return None
    if ratio >= 1.5:
        return "显著放量(>=1.5x)"
    if ratio >= 1.2:
        return "温和放量(1.2-1.5x)"
    if ratio >= 0.8:
        return "平量(0.8-1.2x)"
    if ratio >= 0.4:
        return "缩量(0.4-0.8x)"
    return "极度缩量(<0.4x)"


def compute_tf_features(rows, t):
    closed = [r for r in rows if r[6] < utc(t).timestamp() * 1000]
    if not closed:
        return None
    ohlcs = []
    for r in closed:
        o, h, l, c, v = map(float, r[1:6])
        if (
            not all(math.isfinite(x) for x in (o, h, l, c, v))
            or not (0 < l <= min(o, c) <= max(o, c) <= h)
            or v < 0
        ):
            return None
        ohlcs.append((o, h, l, c, v))

    o, h, l, c, v_last = ohlcs[-1]
    vols = [x[4] for x in ohlcs]
    vol_ratio = None
    if len(vols) >= 4:
        prior = vols[-21:-1]
        avg_v = statistics.mean(prior)
        if avg_v > 0:
            vol_ratio = round(v_last / avg_v, 3)
    vol_state = _classify_volume(vol_ratio)

    do, dh, dl, dc = (Decimal(str(x)) for x in (o, h, l, c))
    a = dh - dl
    b = abs(do - dc)
    u = dh - max(do, dc)
    d = min(do, dc) - dl
    flags = []
    if a:
        if b * 100 <= 35 * a and 2 * u >= a and u >= 2 * b:
            flags.append("严格长上影")
            if d * 100 <= 15 * a:
                flags.append("倒锤子")
        elif 10 * b <= 7 * a and 4 * u >= a and 2 * u >= b and 4 * d <= a:
            flags.append("宽上影")
        if 2 * d >= a and d >= 2 * b:
            flags.append("长下影")
        if min(d, u) * 4 >= a:
            flags.append("双影")
    else:
        flags.append("零振幅")

    # Detect split / reverse-split price gap (>=2.6x or <=0.4x inter-bar, OR >=3.2x/<=0.31x intrabar) and slice clean tail
    split_clean_since = None
    clean_start_idx = 0
    for i in range(len(ohlcs)):
        o_i, _, _, c_i, _ = ohlcs[i]
        if o_i > 0 and c_i > 0:
            intra_r = c_i / o_i
            if intra_r >= 3.2 or intra_r <= 0.31:
                clean_start_idx = i + 1
                continue
        if i >= 1:
            pc_i = ohlcs[i - 1][3]
            if pc_i > 0 and o_i > 0:
                ratio = o_i / pc_i
                if ratio >= 2.6 or ratio <= 0.4:
                    clean_start_idx = i
    if clean_start_idx > 0:
        from datetime import datetime as _dt, timezone as _tz
        flags.append("历史价格断层待核")
        if clean_start_idx < len(closed):
            split_clean_since = _dt.fromtimestamp(float(closed[clean_start_idx][0]) / 1000.0, tz=_tz.utc).strftime("%Y-%m-%d")
    clean_ohlcs = ohlcs[clean_start_idx:] if clean_start_idx < len(ohlcs) else []

    # Timeframe ATR(14) computed strictly on post-gap clean candles
    tf_atr14 = None
    if len(clean_ohlcs) >= 15:
        trs = []
        for i in range(1, len(clean_ohlcs)):
            ch_i, cl_i = clean_ohlcs[i][1], clean_ohlcs[i][2]
            pc_i = clean_ohlcs[i - 1][3]
            trs.append(max(ch_i - cl_i, abs(ch_i - pc_i), abs(cl_i - pc_i)))
        val = sum(trs[:14]) / 14.0
        for tr in trs[14:]:
            val = (val * 13.0 + tr) / 14.0
        tf_atr14 = round(val, 6)

    closes = [x[3] for x in clean_ohlcs]
    pc = closes[-2] if len(closes) >= 2 else None
    ma20 = ma60 = ma120 = boll_mid = boll_upper = boll_lower = None
    prev_ma20 = prev_ma60 = prev_top = prev_bot = None

    if len(closes) >= 20:
        w = closes[-20:]
        ma20 = statistics.mean(w)
        sd = statistics.pstdev(w)
        boll_mid = ma20
        boll_upper = ma20 + 2.0 * sd
        boll_lower = ma20 - 2.0 * sd
        if len(closes) >= 21:
            pw = closes[-21:-1]
            prev_ma20 = statistics.mean(pw)
            psd = statistics.pstdev(pw)
            prev_top = prev_ma20 + 2.0 * psd
            prev_bot = prev_ma20 - 2.0 * psd

    if len(closes) >= 60:
        w60 = closes[-60:]
        ma60 = statistics.mean(w60)
        if len(closes) >= 61:
            prev_ma60 = statistics.mean(closes[-61:-1])

    if len(closes) >= 120:
        ma120 = statistics.mean(closes[-120:])

    if boll_upper is not None and boll_lower is not None:
        if h > boll_upper:
            flags.append(
                "越上轨" + ("轨外" if c > boll_upper else "收回" if c < boll_upper else "贴轨")
            )
        if l < boll_lower:
            flags.append(
                "破下轨" + ("轨外" if c < boll_lower else "收回" if c > boll_lower else "贴轨")
            )
        if min(o, c) < boll_upper < max(o, c):
            flags.append("实体穿上轨")
        if min(o, c) < boll_lower < max(o, c):
            flags.append("实体穿下轨")
        if prev_top is not None and prev_bot is not None and pc is not None:
            if pc > prev_top:
                flags.append(
                    "连续上轨外"
                    if c > boll_upper
                    else "前高轨外转轨内"
                    if c >= boll_lower
                    else "跨轨下行"
                )
            if pc < prev_bot:
                flags.append(
                    "连续下轨外"
                    if c < boll_lower
                    else "前低轨外转轨内"
                    if c <= boll_upper
                    else "跨轨上行"
                )

    if ma20 is not None:
        flags.append("MA20" + ("上" if c > ma20 else "下" if c < ma20 else "平"))
        if prev_ma20 is not None and pc is not None:
            if pc <= prev_ma20 and c > ma20:
                flags.append("上穿MA20")
            if pc >= prev_ma20 and c < ma20:
                flags.append("下穿MA20")

    if ma60 is not None:
        flags.append("MA60" + ("上" if c > ma60 else "下" if c < ma60 else "平"))
        if prev_ma60 is not None and pc is not None:
            if pc <= prev_ma60 and c > ma60:
                flags.append("上穿MA60")
            if pc >= prev_ma60 and c < ma60:
                flags.append("下穿MA60")

    body_pct, lo_wick_r, up_wick_r = _bar_geometry(o, h, l, c)
    macd_hist_state = _compute_macd_hist_state(closes)

    # Time-scaled projected volume ratio on current live unclosed bar
    t_ms = utc(t).timestamp() * 1000.0
    projected_vol_ratio = None
    open_bar = next((r for r in reversed(rows or []) if float(r[0]) <= t_ms <= float(r[6])), None)
    if open_bar and len(vols) >= 4:
        avg_v_open = statistics.mean(vols[-20:])
        elapsed = t_ms - float(open_bar[0])
        if avg_v_open > 0 and elapsed >= 60_000.0:
            total_span = max(elapsed, float(open_bar[6]) - float(open_bar[0]))
            projected_vol_ratio = round((float(open_bar[5]) * (total_span / elapsed)) / avg_v_open, 3)

    # Deterministic volume-vs-candle signals
    prev_l = ohlcs[-2][2] if len(ohlcs) >= 2 else None
    eff_vr = max(vol_ratio or 0.0, projected_vol_ratio or 0.0)
    if eff_vr >= 1.4 and (lo_wick_r >= 0.40 or (c >= o and (prev_l is None or l >= prev_l * 0.995))) and body_pct > -2.5:
        flags.append("放量滞跌承接")
    if eff_vr >= 1.4 and (up_wick_r >= 0.40 or (0.0 <= body_pct < 1.5 and up_wick_r >= 0.25)):
        flags.append("放量滞涨派发")
    if macd_hist_state == "BEAR_SHRINKING":
        flags.append("空头动能衰减")
    if macd_hist_state == "BULL_SHRINKING":
        flags.append("多头动能衰减")

    # V3.6 empirical 1-year pattern quality & synergy tags (strictly backward-compatible flags)
    _pattern_shape_hit = any(
        f in flags for f in ("倒锤子", "严格长上影", "宽上影", "长下影", "上穿MA20", "下穿MA20")
    )
    if vol_ratio is not None and vol_ratio < 0.40 and _pattern_shape_hit:
        flags.append("缩量形态失真")
    if "倒锤子" in flags and vol_ratio is not None and vol_ratio >= 1.30:
        flags.append("放量倒锤子")
    if "上穿MA20" in flags:
        if vol_ratio is not None and vol_ratio >= 1.30:
            flags.append("放量真突破MA20")
        elif vol_ratio is not None and vol_ratio < 0.80:
            flags.append("缩量假突破MA20")
    if "下穿MA20" in flags and vol_ratio is not None and vol_ratio >= 1.30:
        flags.append("放量破位MA20")
    if "MA20上" in flags and "MA60上" in flags and lo_wick_r >= 0.40:
        flags.append("高位长下影派发")
    if (
        ma20 is not None
        and ma60 is not None
        and ma20 < ma60
        and h >= ma20 * 0.985
        and c <= ma20
        and c < o
    ):
        flags.append("空头反抽MA20受阻")
    # Bollinger squeeze (prev bar bandwidth <= 20th percentile of rolling 60 bars) + vol breakout up
    if len(closes) >= 40 and boll_upper is not None and ma20 is not None and vol_ratio is not None and vol_ratio >= 1.30:
        _bws = []
        _start_bw = max(19, len(closes) - 61)
        for _idx in range(_start_bw, len(closes) - 1):
            _w = closes[_idx - 19 : _idx + 1]
            _mu = statistics.mean(_w)
            if _mu > 0:
                _sd = statistics.pstdev(_w)
                _bws.append((4.0 * _sd) / _mu)
        if len(_bws) >= 20:
            _prev_bw = _bws[-1]
            _pct_rank = sum(1 for _x in _bws if _x <= _prev_bw) / len(_bws)
            _pc_ret = ((c / pc - 1.0) * 100.0) if (pc and pc > 0) else body_pct
            if _pct_rank <= 0.20 and (c > boll_upper or (_pc_ret >= 2.0 and c > ma20)):
                flags.append("布林收口放量上破")
    _pc_chg_pct = ((c / pc - 1.0) * 100.0) if (pc and pc > 0) else body_pct
    if max(body_pct, _pc_chg_pct) >= 12.0:
        flags.append("单日暴涨禁追高")

    return TimeframeFeatures(
        close=c,
        ma20=ma20,
        ma60=ma60,
        ma120=ma120,
        boll_mid=boll_mid,
        boll_upper=boll_upper,
        boll_lower=boll_lower,
        volume_ratio=vol_ratio,
        volume_state=vol_state,
        body_pct=body_pct,
        upper_wick_ratio=up_wick_r,
        lower_wick_ratio=lo_wick_r,
        projected_vol_ratio=projected_vol_ratio,
        macd_hist_state=macd_hist_state,
        atr14=tf_atr14,
        split_clean_since=split_clean_since,
        flags=flags,
    )


def _fmt_num(x, decimals=4):
    return f"{x:.{decimals}f}".rstrip("0").rstrip(".")


def build_tech_note(snapshot: TechSnapshot) -> str:
    missing = []
    if snapshot.oi_pct is None:
        oi_str = "OI缺项"
        missing.append("1h OI")
    else:
        oi_str = f"OI{snapshot.oi_pct:+.2f}%"
    if snapshot.funding_pct is None:
        fee_str = "费率缺项"
        missing.append("1h资金费率")
    else:
        fee_str = f"费率{snapshot.funding_pct:+.4f}%"

    parts = [
        f"1h收{_fmt_num(snapshot.close)}({snapshot.trend},量比{snapshot.volume_ratio:.2f},{oi_str},{fee_str})"
    ]
    if snapshot.pattern != "NORMAL":
        parts.append(f"1h形态:{snapshot.pattern}")

    mtf = snapshot.mtf or {}
    for tf in ("1d", "1w", "4h"):
        feat = mtf.get(tf)
        if feat is None:
            continue
        flags_str = ",".join(feat.flags) if feat.flags else "无"
        vol_seg = (
            f",量比{feat.volume_ratio:.2f}x({feat.volume_state})"
            if feat.volume_ratio is not None
            else ""
        )
        if feat.ma20 is not None and feat.boll_upper is not None and feat.boll_lower is not None:
            ma_long_seg = ""
            if feat.ma60 is not None:
                ma_long_seg += f",MA60={_fmt_num(feat.ma60)}"
            if feat.ma120 is not None:
                ma_long_seg += f",MA120={_fmt_num(feat.ma120)}"
            parts.append(
                f"{tf}:MA20={_fmt_num(feat.ma20)}{ma_long_seg},BOLL[{_fmt_num(feat.boll_lower)},{_fmt_num(feat.boll_upper)}]{vol_seg},形态={flags_str}"
            )
        else:
            if "历史价格断层待核" in (feat.flags or []):
                missing.append(f"{tf}历史价格断层待核")
            else:
                missing.append(f"{tf} MA20/BOLL样本不足")
            parts.append(f"{tf}:{vol_seg.lstrip(',') + ',' if vol_seg else ''}形态={flags_str}")

    wf = snapshot.weekly_fallback
    if wf is not None:
        wf_seg = []
        if wf.w_ema5 is not None:
            wf_seg.append(f"EMA5={_fmt_num(wf.w_ema5)}")
        if wf.w_ema10 is not None:
            wf_seg.append(f"EMA10={_fmt_num(wf.w_ema10)}")
        if wf.w_range_pos_4w is not None:
            wf_seg.append(f"4W分位={wf.w_range_pos_4w:.2f}")
        if wf.w_trend_state:
            wf_seg.append(f"状态={wf.w_trend_state}")
        if wf.w_vol_ratio_vs_4w is not None:
            wf_seg.append(f"量比={wf.w_vol_ratio_vs_4w:.2f}x")
        if wf_seg:
            parts.append("1w降级:" + ",".join(wf_seg))

    if missing:
        parts.append("缺项:" + "、".join(missing))
    return "；".join(parts)[:1200]


def extract_tech_note(symbol, rows, t, oi=None, funding=None, mock=False, mtf=None):
    a = [r for r in rows if r[6] < utc(t).timestamp() * 1000][-60:]
    if len(a) < 60 or not 0 < t.timestamp() - a[-1][6] / 1000 <= 3660:
        raise ValueError("stale or insufficient")
    for i, r in enumerate(a):
        o, h, l, c, v = map(float, r[1:6])
        if (
            not all(math.isfinite(x) for x in (o, h, l, c, v))
            or not (
                0 < l <= min(o, c) <= max(o, c) <= h
                and v >= 0
                and r[6] - r[0] == 3599999
            )
            or i
            and r[0] != a[i - 1][6] + 1
        ):
            raise ValueError("bad bars")
    closes = [float(r[4]) for r in a]
    if any(not 0.55 < x / y < 1.9 for x, y in zip(closes[1:], closes)):
        raise ValueError("price discontinuity")
    mean = statistics.mean
    m = mean(closes[-20:])
    long = mean(closes)
    tr = [
        max(float(r[2]), prev) - min(float(r[3]), prev)
        for r, prev in zip(a[1:], closes)
    ]
    atr = mean(tr[:14])
    for z in tr[14:]:
        atr = (13 * atr + z) / 14
    if not atr:
        raise ValueError("zero ATR")
    mtf_features = None
    weekly_fb = None
    swing_vp = None
    if mtf:
        computed = {}
        for tf in ("1d", "1w", "4h"):
            tf_rows = mtf.get(tf)
            if tf_rows:
                feat = compute_tf_features(tf_rows, t)
                if feat is not None:
                    computed[tf] = feat
        if computed:
            mtf_features = computed
        if mtf.get("1w"):
            wf_dict = compute_weekly_fallback(mtf["1w"], t)
            if wf_dict:
                from apps.common.schemas import WeeklyFallback
                weekly_fb = WeeklyFallback(**wf_dict)
        if mtf.get("1d"):
            sv_dict = compute_swing_volume_profile(mtf["1d"], a, t)
            if sv_dict:
                from apps.common.schemas import SwingVolumeProfile
                swing_vp = SwingVolumeProfile(**sv_dict)
    avg_vol = mean(float(r[5]) for r in a[-21:-1])
    snapshot = TechSnapshot(
        symbol=symbol,
        at=datetime.fromtimestamp(a[-1][6] / 1000, UTC),
        close=c,
        ma20=m,
        ma60=long,
        atr14=atr,
        trend="UP" if c > m > long else "DOWN" if c < m < long else "SIDE",
        volume_ratio=v / avg_vol if avg_vol > 0 else 0.0,
        pattern="LONG_UPPER" if h > l and h - max(o, c) >= (h - l) / 2 else "NORMAL",
        move_atr=(c - closes[-2]) / atr,
        oi_pct=oi,
        funding_pct=funding,
        note="",
        mtf=mtf_features,
        weekly_fallback=weekly_fb,
        swing_volume_profile=swing_vp,
    )
    return snapshot.model_copy(update={"note": build_tech_note(snapshot)})


def note(task, payload):
    def parse(r):
        if not isinstance(r.get("note"), str) or not r["note"].strip():
            raise ValueError("empty note")
        return r["note"][:1200]

    return ask(task + '。返回 {"note":"中文记录"}，无证据写待核。', payload, parse)


def summarize_sector_pulse(briefs, macro, mock=False):
    """Hourly local-Qwen sector bull/bear pulse with deterministic macro fallback."""
    from apps.ingestion.macro_collector import analyze_macro_regime

    macro_items = (macro or {}).get("items") if isinstance(macro, dict) else {}
    regime = analyze_macro_regime(macro_items or {})

    if mock:
        return {
            "takeaway": f"离线样本快评：{regime['regime_name']}，{regime['equity_bias']}",
            "bullish": ["AI算力与前沿模型（离线模拟利好）"],
            "bearish": ["无息黄金（离线模拟承压）"],
            "mixed": ["存储与半导体链（离线模拟分化）"],
            "source": "mock",
        }

    def validate(obj):
        if (
            not isinstance(obj.get("takeaway"), str)
            or not obj["takeaway"].strip()
            or not isinstance(obj.get("bullish"), list)
            or not isinstance(obj.get("bearish"), list)
            or not isinstance(obj.get("mixed"), list)
        ):
            raise ValueError("sector_pulse format")
        return {
            "takeaway": obj["takeaway"].strip()[:300],
            "bullish": [str(x).strip()[:160] for x in obj["bullish"][:5] if str(x).strip()],
            "bearish": [str(x).strip()[:160] for x in obj["bearish"][:5] if str(x).strip()],
            "mixed": [str(x).strip()[:160] for x in obj["mixed"][:5] if str(x).strip()],
            "source": "qwen_local",
        }

    compact_news = [
        {
            "tier": b.get("tier") if isinstance(b, dict) else b.tier,
            "source": b.get("source") if isinstance(b, dict) else b.source,
            "symbols": b.get("symbols") if isinstance(b, dict) else b.symbols,
            "summary": (b.get("summary") if isinstance(b, dict) else b.summary)[:220],
        }
        for b in (briefs or [])[:20]
    ]
    payload = {"macro_regime": regime, "news": compact_news}
    try:
        return ask(
            '基于本小时宏观象限与新闻摘要，提炼板块多空快评，严禁编造未提及的事实。返回 {"takeaway":"一句话总纲","bullish":["利好板块及一句原因"],"bearish":["利空板块及一句原因"],"mixed":["分化板块及一句原因"]}。',
            payload,
            validate,
        )
    except Exception:
        sm = regime.get("style_map") or {}
        return {
            "takeaway": f"本地兜底快评：{regime['regime_name']} — {regime['equity_bias']}",
            "bullish": [f"顺周期/AI基建：{sm.get('cyclical_infra', '中性')}"],
            "bearish": [f"黄金避险：{sm.get('gold_haven', '中性')}"],
            "mixed": [f"成长科技：{sm.get('growth_tech', '中性')}"],
            "source": "fallback",
        }


ALIASES = {
    "NVDA": "nvidia|英伟达|輝達",
    "ANT": "anthropic|claude",
    "SPCX": "spacex|space exploration",
    "TEM": "tempus ai",
    "XAU": "gold|黄金",
    "ZHONGJI": "中际旭创|innolight|3308",
    "CXMT": "长鑫|長鑫|688825",
    "UNITREE": "宇树|宇樹|688836",
    "SNDK": "sandisk|闪迪",
    "GOOGL": "alphabet|google|谷歌",
}


def match_symbols(title, include_peers=False):
    from apps.common.sector_map import match_entity_tiers, passes_entity_disambiguation

    direct_hits, peer_hits = match_entity_tiers(title)
    hits = set(direct_hits) | (set(peer_hits) if include_peers else set())
    for sym in SYMBOLS:
        base = sym.removesuffix("USDT")
        aliases = ALIASES.get(base, "(?!)")
        if re.search(
            r"(?<![a-z0-9])" + re.escape(base) + r"(?:usdt)?(?![a-z0-9])|" + aliases,
            title,
            re.I,
        ) and passes_entity_disambiguation(sym, title):
            hits.add(sym)
    return sorted(hits)


def _strip_media_suffix(title: str) -> str:
    return re.sub(r"\s*[-–—|_]\s*[^\-–—|_]{2,18}$", "", str(title or "")).strip()


def _char_bigrams(text: str) -> set[str]:
    clean = re.sub(r"[\W_]+", "", _strip_media_suffix(text).casefold())
    if len(clean) < 2:
        return {clean} if clean else set()
    return {clean[i : i + 2] for i in range(len(clean) - 1)}


def _is_similar_event(title_a: str, title_b: str, threshold: float = 0.55) -> bool:
    ba, bb = _char_bigrams(title_a), _char_bigrams(title_b)
    if not ba or not bb:
        return False
    inter = len(ba & bb)
    union = len(ba | bb)
    return (union > 0) and (inter / union >= threshold)


def select_balanced_news_pool(
    rows: list[dict],
    total_limit: int = 30,
    pool_a_floor: int = 15,
    focus_syms: set[str] | None = None,
    max_per_symbol: int = 4,
) -> tuple[list[dict], dict]:
    """Split news into Pool A (ticker floor, deduped & capped per symbol) and Pool B (macro/geo)."""
    from apps.common.sector_map import match_entity_tiers
    from apps.ingestion.news_collector import is_noise_headline

    pool_a_focus: list[dict] = []
    pool_a_other: list[dict] = []
    pool_b_macro: list[dict] = []
    seen_hashes: set[str] = set()
    seen_titles_by_sym: dict[str, list[str]] = {}
    seen_macro_titles: list[str] = []
    sym_counts: dict[str, int] = {}
    noise_dropped = 0
    dedup_dropped = 0

    for v in rows:
        title = v.get("title") or ""
        if is_noise_headline(v.get("source") or "", title, v.get("summary") or v.get("snippet") or ""):
            noise_dropped += 1
            continue
        sh = v.get("source_hash") or title
        if sh in seen_hashes:
            continue
        blob = title + " " + (v.get("snippet") or "")
        direct, peer = match_entity_tiers(blob)
        all_hits = set(direct) | set(peer) | set(match_symbols(blob))

        if all_hits:
            # Cross-media same-event dedup per symbol
            is_dup = any(
                _is_similar_event(title, prev)
                for s in all_hits
                for prev in seen_titles_by_sym.get(s, [])
            )
            if is_dup:
                dedup_dropped += 1
                seen_hashes.add(sh)
                continue
            # Hard per-symbol cap (prevent single ticker flooding 7-10 slots)
            if any(sym_counts.get(s, 0) >= max_per_symbol for s in all_hits):
                dedup_dropped += 1
                seen_hashes.add(sh)
                continue
            seen_hashes.add(sh)
            for s in all_hits:
                sym_counts[s] = sym_counts.get(s, 0) + 1
                seen_titles_by_sym.setdefault(s, []).append(title)
            if focus_syms and (v.get("category") in ("focus_news", "focus_industry") or bool(focus_syms & all_hits)):
                pool_a_focus.append(v)
            elif str(v.get("tier") or "T3").upper() in ("T1", "T2") or direct:
                pool_a_other.append(v)
            else:
                pool_a_other.append(v)
        else:
            if any(_is_similar_event(title, prev) for prev in seen_macro_titles):
                dedup_dropped += 1
                seen_hashes.add(sh)
                continue
            seen_hashes.add(sh)
            seen_macro_titles.append(title)
            pool_b_macro.append(v)

    pool_a_all = pool_a_focus + pool_a_other
    pool_a_take = pool_a_all[: min(len(pool_a_all), max(pool_a_floor, total_limit - 10))]
    remaining = max(0, total_limit - len(pool_a_take))
    pool_b_take = pool_b_macro[:remaining]
    chosen = (pool_a_take + pool_b_take)[:total_limit]

    stats = {
        "pool_a_count": len(pool_a_take),
        "pool_b_count": len(pool_b_take),
        "noise_dropped_count": noise_dropped,
        "dedup_or_capped_count": dedup_dropped,
        "quota_dropped_count": max(0, len(rows) - len(chosen)),
    }
    return chosen, stats


MAX_ITEM_TIMEOUT_SEC = 20
MAX_CONSECUTIVE_FAILURES = 3


def summarize_news_batch(items: list[dict], llm_call_fn) -> list[dict]:
    """Summarize news items with per-item 20s timeout and 3-strike circuit breaker fallback."""
    results: list[dict] = []
    consecutive_failures = 0
    circuit_open = False
    fallback_count = 0

    for item in items:
        row = dict(item)
        if circuit_open:
            row["summary"] = row.get("title", "")
            row["summary_status"] = "CIRCUIT_FALLBACK_RAW"
            results.append(row)
            fallback_count += 1
            continue

        try:
            enriched = llm_call_fn(row, timeout=MAX_ITEM_TIMEOUT_SEC)
            enriched["summary_status"] = "OK"
            results.append(enriched)
            consecutive_failures = 0
        except Exception as e:
            consecutive_failures += 1
            fallback_count += 1
            row["summary"] = row.get("title", "")
            row["summary_status"] = "TIMEOUT_FALLBACK_RAW"
            row["fallback_reason"] = str(e)[:120]
            results.append(row)
            if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                circuit_open = True

    if fallback_count:
        print(f"[worker] summarize_news_batch fallback_count={fallback_count} circuit_open={circuit_open}")
    return results
