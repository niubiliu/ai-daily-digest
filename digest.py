"""
AI Daily Digest
Fetches RSS feeds → GPT-4o mini scoring & summarization → Gmail delivery
"""

import os
import re
import json
import calendar
import smtplib
import concurrent.futures
from datetime import datetime, timedelta, timezone
from collections import Counter
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import feedparser
from openai import OpenAI

from sources import RSS_SOURCES

# ── Config ────────────────────────────────────────────────────────────────────
OPENAI_API_KEY   = os.environ["OPENAI_API_KEY"]
GMAIL_USER       = os.environ["GMAIL_USER"]
GMAIL_APP_PASS   = os.environ["GMAIL_APP_PASSWORD"]
RECIPIENT_EMAIL  = os.environ.get("RECIPIENT_EMAIL", GMAIL_USER)
TOP_N            = int(os.environ.get("TOP_N", "15"))
HOURS_BACK       = int(os.environ.get("HOURS_BACK", "36"))  # 36h covers timezone drift

client = OpenAI(api_key=OPENAI_API_KEY)


# ── Feed Fetching ─────────────────────────────────────────────────────────────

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


def fetch_feed(source: dict) -> list[dict]:
    try:
        feed = feedparser.parse(source["url"], request_headers={"User-Agent": "AI-Daily-Digest/1.0"})
        cutoff = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)
        articles = []
        for entry in feed.entries[:30]:  # cap per source
            pub = _parse_date(entry)
            if pub is not None and pub < cutoff:
                continue  # too old
            snippet = _strip_html(getattr(entry, "summary", "") or getattr(entry, "description", ""))[:400]
            articles.append({
                "title":     (entry.get("title") or "").strip(),
                "url":       entry.get("link", ""),
                "snippet":   snippet,
                "published": pub.isoformat() if pub else "",
                "source":    source["name"],
                "category":  source["category"],
                "score":     0,
            })
        return articles
    except Exception as e:
        print(f"  [SKIP] {source['name']}: {e}")
        return []


def fetch_all() -> list[dict]:
    print(f"Fetching {len(RSS_SOURCES)} feeds (parallel)...")
    articles = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        for result in ex.map(fetch_feed, RSS_SOURCES):
            articles.extend(result)

    # Deduplicate by normalised title
    seen, deduped = set(), []
    for a in articles:
        key = re.sub(r"\W+", "", a["title"].lower())[:60]
        if key and key not in seen:
            seen.add(key)
            deduped.append(a)

    print(f"  → {len(deduped)} unique articles")
    return deduped


# ── Scoring ───────────────────────────────────────────────────────────────────

def _chunk(lst, n):
    for i in range(0, len(lst), n):
        yield lst[i:i + n]


def score_articles(articles: list[dict]) -> list[dict]:
    """Score all articles in batches of 60. Returns sorted by score desc."""
    print("Scoring articles...")
    for batch in _chunk(articles, 60):
        lines = "\n".join(f"{i+1}. [{a['source']}] {a['title']}" for i, a in enumerate(batch))
        prompt = (
            "You are an AI/tech news curator. Score each article 1–10 for relevance to AI practitioners "
            "(researchers, engineers, product managers).\n"
            "Criteria: AI/ML relevance 40%, importance/impact 30%, practical value 30%.\n\n"
            f"Articles:\n{lines}\n\n"
            "Return ONLY a JSON array of integers, one score per article, in order. "
            "Example: [8,3,9,5,...]"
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
            print(f"  [WARN] scoring error: {e}")
            scores = [5] * len(batch)

        for i, art in enumerate(batch):
            art["score"] = scores[i] if i < len(scores) else 5

    return sorted(articles, key=lambda x: x["score"], reverse=True)


# ── Summarisation ─────────────────────────────────────────────────────────────

def summarise_top(articles: list[dict]) -> list[dict]:
    """Generate structured summaries for top articles."""
    print(f"Summarising top {len(articles)} articles...")
    block = "\n\n".join(
        f"Article {i+1}:\nTitle: {a['title']}\nSource: {a['source']}\nSnippet: {a['snippet']}"
        for i, a in enumerate(articles)
    )
    prompt = (
        "You are writing a bilingual AI daily digest for Chinese-speaking AI professionals.\n"
        "For each article provide:\n"
        "  zh_title   – concise Chinese translation of the title\n"
        "  summary    – 2-3 sentences English: problem → key insight → takeaway\n"
        "  why_cn     – one-sentence Chinese: why this matters today\n"
        "  keywords   – 2-3 short English keywords\n\n"
        f"Articles:\n{block}\n\n"
        "Return a JSON array (one object per article) with keys: index, zh_title, summary, why_cn, keywords."
    )
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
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
        print(f"  [WARN] summarise error: {e}")
    return articles


# ── Email Rendering ───────────────────────────────────────────────────────────

def _score_badge(score: int) -> str:
    color = "#e74c3c" if score >= 8 else "#e67e22" if score >= 6 else "#95a5a6"
    return (
        f'<span style="background:{color};color:#fff;border-radius:50%;'
        f'display:inline-block;width:26px;height:26px;line-height:26px;'
        f'text-align:center;font-size:13px;font-weight:bold;">{score}</span>'
    )


def render_html(top: list[dict], all_articles: list[dict]) -> str:
    today_cn = datetime.now().strftime("%Y年%m月%d日")
    today_en = datetime.now().strftime("%Y-%m-%d")
    cat_counts = Counter(a["category"] for a in all_articles)

    cat_pills = "".join(
        f'<span style="margin:2px 6px 2px 0;padding:3px 10px;background:#ecf0f1;'
        f'border-radius:12px;font-size:12px;display:inline-block;">'
        f'<b>{cat}</b> {cnt}</span>'
        for cat, cnt in cat_counts.most_common()
    )

    cards = ""
    for i, a in enumerate(top, 1):
        zh    = a.get("zh_title") or a["title"]
        summ  = a.get("summary") or a["snippet"] or ""
        why   = a.get("why_cn", "")
        kws   = a.get("keywords", [])
        score = a.get("score", 0)
        kw_html = "".join(
            f'<span style="background:#e8f4fd;padding:2px 8px;border-radius:10px;'
            f'font-size:11px;margin-right:4px;">{k}</span>'
            for k in kws
        )
        border = "#e74c3c" if score >= 8 else "#e67e22" if score >= 6 else "#bdc3c7"
        cards += f"""
<div style="border-left:4px solid {border};padding:14px 16px;margin-bottom:14px;
            background:#fafafa;border-radius:0 8px 8px 0;">
  <div style="display:flex;align-items:flex-start;gap:10px;">
    <div style="flex:1;">
      <div style="font-size:11px;color:#95a5a6;margin-bottom:4px;">
        #{i} · {a['source']} · {a['category']}
      </div>
      <h3 style="margin:0 0 6px;font-size:15px;line-height:1.4;">
        <a href="{a['url']}" style="color:#2c3e50;text-decoration:none;">{zh}</a>
      </h3>
      <p style="margin:0 0 6px;color:#555;font-size:13px;line-height:1.6;">{summ}</p>
      {"<p style='margin:0 0 6px;color:#c0392b;font-size:12px;'>💡 " + why + "</p>" if why else ""}
      <div>{kw_html}</div>
    </div>
    <div style="flex-shrink:0;">{_score_badge(score)}</div>
  </div>
</div>"""

    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
</head>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
             max-width:680px;margin:0 auto;padding:20px;color:#2c3e50;background:#fff;">

  <!-- Header -->
  <div style="background:linear-gradient(135deg,#667eea,#764ba2);
              padding:24px;border-radius:12px;margin-bottom:20px;color:#fff;">
    <div style="font-size:22px;font-weight:700;">🤖 AI Daily Digest</div>
    <div style="opacity:.85;margin-top:4px;">{today_cn} &nbsp;·&nbsp; {today_en}</div>
  </div>

  <!-- Stats row -->
  <table width="100%" cellspacing="0" cellpadding="0" style="margin-bottom:20px;">
    <tr>
      <td width="33%" style="padding:4px;">
        <div style="background:#f0f4ff;padding:14px;border-radius:8px;text-align:center;">
          <div style="font-size:26px;font-weight:700;color:#667eea;">{len(all_articles)}</div>
          <div style="font-size:11px;color:#7f8c8d;">今日抓取文章</div>
        </div>
      </td>
      <td width="33%" style="padding:4px;">
        <div style="background:#f0fff4;padding:14px;border-radius:8px;text-align:center;">
          <div style="font-size:26px;font-weight:700;color:#27ae60;">
            {len(set(a['source'] for a in all_articles))}
          </div>
          <div style="font-size:11px;color:#7f8c8d;">信息源</div>
        </div>
      </td>
      <td width="33%" style="padding:4px;">
        <div style="background:#fff8f0;padding:14px;border-radius:8px;text-align:center;">
          <div style="font-size:26px;font-weight:700;color:#e67e22;">{len(top)}</div>
          <div style="font-size:11px;color:#7f8c8d;">AI 精选</div>
        </div>
      </td>
    </tr>
  </table>

  <!-- Category overview -->
  <div style="background:#f8f9fa;padding:12px 14px;border-radius:8px;
              margin-bottom:20px;font-size:12px;">
    📊 分类概览：{cat_pills}
  </div>

  <!-- Top articles -->
  <h2 style="font-size:17px;margin:0 0 12px;">🔥 今日精选 TOP {len(top)}</h2>
  {cards}

  <!-- Footer -->
  <div style="margin-top:28px;padding-top:14px;border-top:1px solid #ecf0f1;
              font-size:11px;color:#bdc3c7;text-align:center;">
    AI Daily Digest · 由 GPT-4o mini 自动生成 · {today_en}
  </div>
</body></html>"""


# ── Email Sending ─────────────────────────────────────────────────────────────

def send_email(html: str, subject: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = GMAIL_USER
    msg["To"]      = RECIPIENT_EMAIL
    msg.attach(MIMEText(html, "html", "utf-8"))

    with smtplib.SMTP("smtp.gmail.com", 587) as s:
        s.starttls()
        s.login(GMAIL_USER, GMAIL_APP_PASS)
        s.sendmail(GMAIL_USER, RECIPIENT_EMAIL, msg.as_string())
    print(f"  → Email sent to {RECIPIENT_EMAIL}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    all_articles = fetch_all()
    if not all_articles:
        print("No articles — aborting.")
        return

    scored  = score_articles(all_articles)
    top     = summarise_top(scored[:TOP_N])
    html    = render_html(top, all_articles)

    date_str = datetime.now().strftime("%m/%d")
    subject  = f"🤖 AI Daily Digest {date_str} · {len(all_articles)} 篇 → 精选 {len(top)} 篇"
    send_email(html, subject)
    print("Done.")


if __name__ == "__main__":
    main()
