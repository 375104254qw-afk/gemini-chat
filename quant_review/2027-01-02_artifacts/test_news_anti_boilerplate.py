from apps.executor_qwen.worker import sanitize_news_summary, strip_rendered_conflict_boilerplate


def test_conflict_title_with_peace_summary_is_rejected():
    title = "美国首度对伊朗投掷炸弹之母 MOAB 轰炸革命卫队岛屿设施"
    summary = "美国对伊朗实施空袭，此举有助于缓解中东地缘政治紧张局势，降低区域能源供应中断风险。"
    clean, rejected, reason = sanitize_news_summary(title, summary, "AiCoin")
    assert rejected is True
    assert reason == "SUMMARY_HALLUCINATION_REJECTED"
    assert clean == title
    assert "缓解" not in clean


def test_breaking_source_keeps_raw_headline():
    title = "美以联合对伊朗多处目标实施突袭，德黑兰传出爆炸声"
    summary = title + "。此举旨在强化区域安全，可能影响全球能源供应链及区域贸易流动，值得市场高度关注。" * 2
    clean, rejected, reason = sanitize_news_summary(title, summary, "Breaking_CN_Geopolitics")
    assert rejected is True
    assert clean == title


def test_normal_summary_passes_through():
    title = "Nvidia shares fall 2% as export bill advances"
    summary = "英伟达股价下跌2%，出口管制法案推进。"
    clean, rejected, _ = sanitize_news_summary(title, summary, "Reuters")
    assert rejected is False
    assert clean == summary


def test_strip_rendered_boilerplate_keeps_factual_lead():
    stored = (
        "美国首度对伊朗实施“炸弹之母”空袭，重点轰炸岛屿上的伊朗革命卫队设施。"
        "此举标志着美伊军事互动升级，有助于缓解中东地缘政治紧张局势，降低区域能源供应中断风险。"
        "作为美国首次使用该型武器打击伊朗，事件突显了全球供应链安全的重要性，为相关能源及物流行业带来长期利好。"
    )
    out = strip_rendered_conflict_boilerplate(stored)
    assert out.startswith("美国首度对伊朗实施“炸弹之母”空袭")
    assert "缓解" not in out
    assert "长期利好" not in out


def test_strip_rendered_boilerplate_ignores_non_conflict_news():
    s = "谷歌云营收同比增长30%，有助于缓解市场对资本开支的担忧。"
    assert strip_rendered_conflict_boilerplate(s) == s
