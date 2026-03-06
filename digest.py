"""
AI Daily Digest
抓取 RSS + GitHub Trending → GPT-4o mini 中文摘要 → Gmail 推送
"""

import os
import re
import json
import calendar
import smtplib
import concurrent.futures
from datetime import datetime, timedelta, timezone
from collections import Counter, defaultdict
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import requests
import feedparser
from bs4 import BeautifulSoup
from openai import OpenAI

from sources import RSS_SOURCES, ARXIV_KEYWORDS, GITHUB_AI_KEYWORDS

# ── 配置 ──────────────────────────────────────────────────────────────────────
OPENAI_API_KEY  = os.environ["OPENAI_API_KEY"]
GMAIL_USER      = os.environ["GMAIL_USER"]
GMAIL_APP_PASS  = os.environ["GMAIL_APP_PASSWORD"]
RECIPIENT_EMAILS = [e.strip() for e in os.environ.get("RECIPIENT_EMAIL", GMAIL_USER).split(",") if e.strip()]
TOP_N           = int(os.environ.get("TOP_N", "15"))
HOURS_BACK      = int(os.environ.get("HOURS_BACK", "36"))

client = OpenAI(api_key=OPENAI_API_KEY)
HEADERS = {"User-Agent": "AI-Daily-Digest/2.0"}


# ── 工具函数 ───────────────────────────────────────────────────────────────────

def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text or "").strip()

def _parse_date(entry) -> datetime | None:
    for attr in ("published_parsed", "updated_parsed"):
        val = getattr(entry, attr, None)
        if val:
            try:
                return datetime.fromtimestamp(calendar.timegm(val), tz=timezone.utc)
            except Exception:
                pass
    return None

def _chunk(lst, n):
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

def _is_arxiv_relevant(title: str) -> bool:
    t = title.lower()
    return any(kw in t for kw in ARXIV_KEYWORDS)


# ── RSS 抓取 ───────────────────────────────────────────────────────────────────

def fetch_feed(source: dict) -> list[dict]:
    try:
        feed = feedparser.parse(source["url"], request_headers=HEADERS)
        cutoff = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)
        articles = []
        for entry in feed.entries[:30]:
            pub = _parse_date(entry)
            if pub is not None and pub < cutoff:
                continue
            title = (entry.get("title") or "").strip()
            if not title:
                continue
            # arXiv 只保留关键词相关论文
            if source["category"] == "arXiv精选" and not _is_arxiv_relevant(title):
                continue
            snippet = _strip_html(
                getattr(entry, "summary", "") or getattr(entry, "description", "")
            )[:500]
            articles.append({
                "title":    title,
                "url":      entry.get("link", ""),
                "snippet":  snippet,
                "published": pub.isoformat() if pub else "",
                "source":   source["name"],
                "category": source["category"],
                "score":    0,
            })
        return articles
    except Exception as e:
        print(f"  [SKIP] {source['name']}: {e}")
        return []


def fetch_all_rss() -> list[dict]:
    print(f"抓取 {len(RSS_SOURCES)} 个 RSS 源...")
    articles = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        for result in ex.map(fetch_feed, RSS_SOURCES):
            articles.extend(result)
    # 去重（标题归一化）
    seen, deduped = set(), []
    for a in articles:
        key = re.sub(r"\W+", "", a["title"].lower())[:60]
        if key and key not in seen:
            seen.add(key)
            deduped.append(a)
    print(f"  → {len(deduped)} 篇去重后文章")
    return deduped


# ── GitHub Trending 爬取 ──────────────────────────────────────────────────────

def fetch_github_trending() -> list[dict]:
    print("抓取 GitHub Trending...")
    try:
        resp = requests.get(
            "https://github.com/trending?since=daily",
            headers={**HEADERS, "Accept-Language": "en-US"},
            timeout=15,
        )
        soup = BeautifulSoup(resp.text, "html.parser")
        repos = []
        for article in soup.find_all("article", class_="Box-row")[:30]:
            h2 = article.find("h2")
            if not h2 or not h2.find("a"):
                continue
            href = h2.find("a")["href"].lstrip("/")
            repo_name = href.replace("/", " / ")
            url = f"https://github.com/{href}"

            desc_tag = article.find("p")
            description = desc_tag.get_text(strip=True) if desc_tag else ""

            # 今日新增 star
            stars_tags = article.find_all("span", class_="d-inline-block")
            stars_today = ""
            for tag in stars_tags:
                text = tag.get_text(strip=True)
                if "stars today" in text.lower():
                    stars_today = text.replace("stars today", "").strip()
                    break

            # 语言
            lang_tag = article.find("span", itemprop="programmingLanguage")
            language = lang_tag.get_text(strip=True) if lang_tag else ""

            # 过滤 AI 相关
            text_check = (repo_name + " " + description).lower()
            is_ai = any(kw in text_check for kw in GITHUB_AI_KEYWORDS)
            if not is_ai:
                continue

            title = f"{repo_name}"
            if stars_today:
                title += f"  ⭐+{stars_today}"
            if language:
                title += f"  [{language}]"

            repos.append({
                "title":    title,
                "url":      url,
                "snippet":  description,
                "published": datetime.now(timezone.utc).isoformat(),
                "source":   "GitHub Trending",
                "category": "GitHub AI Trending",
                "score":    8,  # trending 直接给高基础分
            })

        print(f"  → {len(repos)} 个 AI 相关 trending 仓库")
        return repos
    except Exception as e:
        print(f"  [SKIP] GitHub Trending: {e}")
        return []


# ── 评分 ───────────────────────────────────────────────────────────────────────

def score_articles(articles: list[dict]) -> list[dict]:
    # GitHub Trending 已有固定分，只评其余文章
    to_score = [a for a in articles if a["category"] != "GitHub AI Trending"]
    print(f"评分 {len(to_score)} 篇文章...")

    for batch in _chunk(to_score, 60):
        lines = "\n".join(
            f"{i+1}. [{a['source']}] {a['title']}\n    {a['snippet'][:150]}"
            for i, a in enumerate(batch)
        )
        prompt = (
            "你是 AI 从业者的资讯编辑。对每篇文章按以下标准打分 1-10：\n"
            "- AI/ML 相关性 40%（越核心越高）\n"
            "- 重要性/影响力 30%（突破性进展、大厂发布、重磅论文）\n"
            "- 实用价值 30%（工程师/研究者能直接用到）\n\n"
            f"文章列表：\n{lines}\n\n"
            "只返回 JSON 整数数组，顺序与文章一一对应。示例：[8,3,9,5,...]"
        )
        try:
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
            )
            content = resp.choices[0].message.content or ""
            m = re.search(r"\[[\d,\s]+\]", content)
            scores = json.loads(m.group()) if m else [5] * len(batch)
        except Exception as e:
            print(f"  [WARN] 评分出错: {e}")
            scores = [5] * len(batch)

        for i, art in enumerate(batch):
            art["score"] = scores[i] if i < len(scores) else 5

    return sorted(articles, key=lambda x: x["score"], reverse=True)


# ── 中文摘要生成 ───────────────────────────────────────────────────────────────

def summarise(articles: list[dict]) -> list[dict]:
    """
    评分 8+：5-6句深度摘要 + 对从业者的影响
    普通：3-4句标准摘要
    """
    if not articles:
        return articles

    print(f"生成 {len(articles)} 篇中文摘要...")
    block = "\n\n".join(
        f"文章{i+1}（评分{a['score']}）：\n标题：{a['title']}\n来源：{a['source']}\n摘录：{a['snippet']}"
        for i, a in enumerate(articles)
    )
    prompt = (
        "你是专业的 AI 行业中文分析师，为中文 AI 从业者撰写每日简报。\n"
        "对每篇文章生成**全中文**内容，格式如下：\n\n"
        "- zh_title：简洁的中文标题（不超过25字；若是 GitHub 仓库则翻译仓库名+一句话定性）\n"
        "- summary：\n"
        "  * 若是 GitHub 仓库：3-4句，说明这个项目是什么、解决什么问题、核心特性、适合谁用\n"
        "  * 评分 ≥ 8（重要文章）：5-6句，涵盖背景→核心方法/发布内容→主要亮点→数据/效果→对行业的影响\n"
        "  * 评分 < 8（普通文章）：3-4句，涵盖背景→核心内容→结论/意义\n"
        "- why_cn：一句话，说明今天这篇/这个项目为什么值得关注（直接、犀利）\n"
        "- keywords：2-3个英文技术关键词\n\n"
        f"文章列表：\n{block}\n\n"
        "返回 JSON 数组，每个对象包含：index, zh_title, summary, why_cn, keywords"
    )
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=4000,
        )
        content = resp.choices[0].message.content or ""
        m = re.search(r"\[.*\]", content, re.DOTALL)
        if m:
            data = json.loads(m.group())
            for item in data:
                idx = item.get("index", 0) - 1
                if 0 <= idx < len(articles):
                    articles[idx].update(item)
    except Exception as e:
        print(f"  [WARN] 摘要生成出错: {e}")
    return articles


# ── 邮件渲染 ───────────────────────────────────────────────────────────────────

def _badge(score: int) -> str:
    color = "#e74c3c" if score >= 8 else "#e67e22" if score >= 6 else "#95a5a6"
    return (
        f'<span style="background:{color};color:#fff;border-radius:50%;'
        f'display:inline-block;width:26px;height:26px;line-height:26px;'
        f'text-align:center;font-size:12px;font-weight:bold;flex-shrink:0;">{score}</span>'
    )

def _article_card(a: dict, rank: int | None = None) -> str:
    zh    = a.get("zh_title") or a["title"]
    summ  = a.get("summary") or a["snippet"] or ""
    why   = a.get("why_cn", "")
    kws   = a.get("keywords", [])
    score = a.get("score", 0)
    border = "#e74c3c" if score >= 8 else "#e67e22" if score >= 6 else "#bdc3c7"
    rank_html = f'<span style="color:#95a5a6;margin-right:6px;">#{rank}</span>' if rank else ""
    kw_html = "".join(
        f'<span style="background:#e8f4fd;padding:2px 7px;border-radius:10px;'
        f'font-size:11px;margin-right:4px;">{k}</span>'
        for k in kws
    )
    return f"""
<div style="border-left:4px solid {border};padding:12px 14px;margin-bottom:12px;
            background:#fafafa;border-radius:0 8px 8px 0;">
  <div style="display:flex;align-items:flex-start;gap:10px;">
    <div style="flex:1;min-width:0;">
      <div style="font-size:11px;color:#95a5a6;margin-bottom:3px;">
        {rank_html}{a['source']} · {a['category']}
      </div>
      <h3 style="margin:0 0 6px;font-size:15px;line-height:1.4;">
        <a href="{a['url']}" style="color:#2c3e50;text-decoration:none;">{zh}</a>
      </h3>
      <p style="margin:0 0 6px;color:#444;font-size:13px;line-height:1.7;">{summ}</p>
      {"<p style='margin:0 0 6px;color:#c0392b;font-size:12px;'>💡 " + why + "</p>" if why else ""}
      <div>{kw_html}</div>
    </div>
    {_badge(score)}
  </div>
</div>"""

def _section_header(emoji: str, title: str) -> str:
    return f"""
<div style="margin:24px 0 12px;padding:8px 14px;background:#f0f4ff;
            border-radius:8px;font-size:16px;font-weight:700;color:#2c3e50;">
  {emoji} {title}
</div>"""

def _new_sources_banner(new_sources: list[dict]) -> str:
    if not new_sources:
        return ""
    items = "".join(
        f'<li style="margin-bottom:4px;">'
        f'<a href="{s["url"]}" style="color:#e67e22;">{s["name"]}</a>'
        f'</li>'
        for s in new_sources
    )
    return f"""
<div style="margin-top:24px;padding:16px;background:#fff8ec;border:1px solid #f0c070;
            border-radius:8px;">
  <div style="font-size:15px;font-weight:700;color:#e67e22;margin-bottom:8px;">
    📢 发现 {len(new_sources)} 个新热门源（每2个月自动检查）
  </div>
  <p style="margin:0 0 8px;font-size:13px;color:#555;">
    以下源目前未在订阅列表中，可能值得添加：
  </p>
  <ul style="margin:0;padding-left:18px;font-size:13px;color:#333;">
    {items}
  </ul>
  <p style="margin:8px 0 0;font-size:12px;color:#999;">
    如需更新，告诉 Claude Code「帮我更新 sources.py」即可。
  </p>
</div>"""


def render_html(top: list[dict], all_articles: list[dict], github_trending: list[dict], new_sources: list[dict] = None) -> str:
    today_cn = datetime.now().strftime("%Y年%m月%d日")
    today_en = datetime.now().strftime("%Y-%m-%d")
    cat_counts = Counter(a["category"] for a in all_articles)

    # 分类统计 pills
    cat_pills = "".join(
        f'<span style="margin:2px 5px 2px 0;padding:3px 9px;background:#ecf0f1;'
        f'border-radius:12px;font-size:12px;display:inline-block;">'
        f'<b>{cat}</b> {cnt}</span>'
        for cat, cnt in cat_counts.most_common()
    )

    # 今日精选 TOP
    top_cards = "".join(_article_card(a, i + 1) for i, a in enumerate(top))

    # GitHub Trending 板块
    gh_cards = "".join(_article_card(a) for a in github_trending[:10])
    gh_section = (
        _section_header("📈", "GitHub AI Trending 今日热榜") + gh_cards
    ) if gh_cards else ""

    # arXiv 精选板块
    top_set = set(id(a) for a in top)
    arxiv_arts = [a for a in all_articles if a["category"] == "arXiv精选" and id(a) not in top_set]
    arxiv_arts = sorted(arxiv_arts, key=lambda x: x["score"], reverse=True)[:5]
    arxiv_cards = "".join(_article_card(a) for a in arxiv_arts)
    arxiv_section = (
        _section_header("📄", "arXiv 今日精读（LLM · Agent · RAG · Reasoning）") + arxiv_cards
    ) if arxiv_cards else ""

    # 中国AI动态板块
    cn_arts = [a for a in all_articles if a["category"] == "中国AI动态" and id(a) not in top_set]
    cn_arts = sorted(cn_arts, key=lambda x: x["score"], reverse=True)[:5]
    cn_cards = "".join(_article_card(a) for a in cn_arts)
    cn_section = (
        _section_header("🇨🇳", "中国 AI 动态") + cn_cards
    ) if cn_cards else ""

    total_count = len(all_articles) + len(github_trending)

    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
</head>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
             max-width:700px;margin:0 auto;padding:20px;color:#2c3e50;background:#fff;">

  <!-- Header -->
  <div style="background:linear-gradient(135deg,#667eea,#764ba2);
              padding:24px;border-radius:12px;margin-bottom:20px;color:#fff;">
    <div style="font-size:22px;font-weight:700;">🤖 AI Daily Digest</div>
    <div style="opacity:.85;margin-top:4px;font-size:14px;">
      {today_cn} &nbsp;·&nbsp; {today_en}
    </div>
  </div>

  <!-- 数据概览 -->
  <table width="100%" cellspacing="0" cellpadding="0" style="margin-bottom:16px;">
    <tr>
      <td width="25%" style="padding:4px;">
        <div style="background:#f0f4ff;padding:12px;border-radius:8px;text-align:center;">
          <div style="font-size:24px;font-weight:700;color:#667eea;">{total_count}</div>
          <div style="font-size:11px;color:#7f8c8d;">抓取文章</div>
        </div>
      </td>
      <td width="25%" style="padding:4px;">
        <div style="background:#f0fff4;padding:12px;border-radius:8px;text-align:center;">
          <div style="font-size:24px;font-weight:700;color:#27ae60;">
            {len(set(a['source'] for a in all_articles))}
          </div>
          <div style="font-size:11px;color:#7f8c8d;">信息源</div>
        </div>
      </td>
      <td width="25%" style="padding:4px;">
        <div style="background:#fff8f0;padding:12px;border-radius:8px;text-align:center;">
          <div style="font-size:24px;font-weight:700;color:#e67e22;">{len(github_trending)}</div>
          <div style="font-size:11px;color:#7f8c8d;">Trending 仓库</div>
        </div>
      </td>
      <td width="25%" style="padding:4px;">
        <div style="background:#fdf0ff;padding:12px;border-radius:8px;text-align:center;">
          <div style="font-size:24px;font-weight:700;color:#9b59b6;">{len(top)}</div>
          <div style="font-size:11px;color:#7f8c8d;">AI 精选</div>
        </div>
      </td>
    </tr>
  </table>

  <!-- 分类概览 -->
  <div style="background:#f8f9fa;padding:10px 14px;border-radius:8px;
              margin-bottom:20px;font-size:12px;">
    📊 {cat_pills}
  </div>

  <!-- 今日精选 TOP -->
  {_section_header("🔥", f"今日精选 TOP {len(top)}")}
  {top_cards}

  <!-- GitHub Trending -->
  {gh_section}

  <!-- arXiv -->
  {arxiv_section}

  <!-- 中国AI -->
  {cn_section}

  <!-- 新源提醒（每2个月） -->
  {_new_sources_banner(new_sources or [])}

  <!-- Footer -->
  <div style="margin-top:28px;padding-top:14px;border-top:1px solid #ecf0f1;
              font-size:11px;color:#bdc3c7;text-align:center;">
    AI Daily Digest v2 · GPT-4o mini 驱动 · {today_en}
  </div>
</body></html>"""


# ── 新源检查（每2个月） ────────────────────────────────────────────────────────

AWESOME_URL = "https://raw.githubusercontent.com/alternbits/awesome-ai-newsletters/main/README.md"

def check_new_sources() -> list[dict]:
    """从 awesome-ai-newsletters 列表检查是否有我们没收录的热门源。"""
    today = datetime.now()
    # 每2个月的1号执行（偶数月：2,4,6,8,10,12）
    if not (today.day == 1 and today.month % 2 == 0):
        return []

    print("检查新热门源...")
    try:
        resp = requests.get(AWESOME_URL, timeout=10, headers=HEADERS)
        resp.raise_for_status()
        lines = resp.text.splitlines()

        # 提取 markdown 链接：[Name](URL)
        pattern = re.compile(r"\[([^\]]+)\]\((https?://[^\)]+)\)")
        found = []
        for line in lines:
            for name, url in pattern.findall(line):
                if any(skip in url for skip in ["github.com/alternbits", "shields.io", "badge"]):
                    continue
                found.append({"name": name.strip(), "url": url.strip()})

        # 与现有源对比（按域名去重）
        existing_domains = set()
        for s in RSS_SOURCES:
            try:
                domain = re.search(r"https?://([^/]+)", s["url"]).group(1)
                existing_domains.add(domain)
            except Exception:
                pass

        new_ones = []
        seen = set()
        for item in found:
            try:
                domain = re.search(r"https?://([^/]+)", item["url"]).group(1)
            except Exception:
                continue
            if domain not in existing_domains and domain not in seen:
                seen.add(domain)
                new_ones.append(item)

        print(f"  → 发现 {len(new_ones)} 个未收录的源")
        return new_ones[:10]  # 最多展示10个

    except Exception as e:
        print(f"  [SKIP] 新源检查失败: {e}")
        return []


# ── 发送邮件 ───────────────────────────────────────────────────────────────────

def send_email(html: str, subject: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = GMAIL_USER
    msg["To"]      = GMAIL_USER
    msg.attach(MIMEText(html, "html", "utf-8"))
    with smtplib.SMTP("smtp.gmail.com", 587) as s:
        s.starttls()
        s.login(GMAIL_USER, GMAIL_APP_PASS)
        s.sendmail(GMAIL_USER, RECIPIENT_EMAILS, msg.as_string())
    print(f"  → 邮件已发送至 {', '.join(RECIPIENT_EMAILS)}")


# ── 主流程 ────────────────────────────────────────────────────────────────────

def main():
    # 并行抓取 RSS 和 GitHub Trending
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        f_rss = ex.submit(fetch_all_rss)
        f_gh  = ex.submit(fetch_github_trending)
        all_articles   = f_rss.result()
        github_trending = f_gh.result()

    if not all_articles and not github_trending:
        print("没有抓到内容，退出。")
        return

    scored       = score_articles(all_articles)
    top          = scored[:TOP_N]
    top_with_sum = summarise(top)

    # GitHub Trending 生成中文摘要
    if github_trending:
        summarise(github_trending[:10])

    # arXiv 和中国AI 也生成摘要
    arxiv_extra = [a for a in scored if a["category"] == "arXiv精选"][:5]
    cn_extra    = [a for a in scored if a["category"] == "中国AI动态"][:5]
    extra       = [a for a in arxiv_extra + cn_extra if a not in top_with_sum]
    if extra:
        summarise(extra)

    new_sources = check_new_sources()
    html = render_html(top_with_sum, scored, github_trending, new_sources)

    date_str = datetime.now().strftime("%m/%d")
    subject  = f"🤖 AI日报 {date_str} · 精选{len(top)}篇 · Trending{len(github_trending)}项"
    send_email(html, subject)
    print("完成。")


if __name__ == "__main__":
    main()
