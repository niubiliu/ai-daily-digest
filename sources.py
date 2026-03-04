"""
AI & Tech RSS Sources
~55 curated feeds covering AI labs, news, research, and engineering.
"""

RSS_SOURCES = [
    # ── AI Labs ──────────────────────────────────────────────────────────────
    {"name": "OpenAI Blog",        "url": "https://openai.com/blog/rss.xml",                               "category": "AI Labs"},
    {"name": "Anthropic Blog",     "url": "https://www.anthropic.com/rss.xml",                             "category": "AI Labs"},
    {"name": "Google DeepMind",    "url": "https://deepmind.google/blog/rss.xml",                          "category": "AI Labs"},
    {"name": "Google AI Blog",     "url": "https://blog.research.google/feeds/posts/default",              "category": "AI Labs"},
    {"name": "Meta AI",            "url": "https://ai.meta.com/blog/feed/",                                "category": "AI Labs"},
    {"name": "Microsoft Research", "url": "https://www.microsoft.com/en-us/research/feed/",                "category": "AI Labs"},
    {"name": "HuggingFace Blog",   "url": "https://huggingface.co/blog/feed.xml",                          "category": "AI Labs"},
    {"name": "Mistral AI Blog",    "url": "https://mistral.ai/news/rss.xml",                               "category": "AI Labs"},
    {"name": "Cohere Blog",        "url": "https://cohere.com/blog/rss",                                   "category": "AI Labs"},
    {"name": "Together AI Blog",   "url": "https://www.together.ai/blog/rss.xml",                          "category": "AI Labs"},

    # ── AI/ML News ───────────────────────────────────────────────────────────
    {"name": "TechCrunch AI",      "url": "https://techcrunch.com/category/artificial-intelligence/feed/", "category": "News"},
    {"name": "VentureBeat AI",     "url": "https://venturebeat.com/category/ai/feed/",                     "category": "News"},
    {"name": "The Verge AI",       "url": "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml", "category": "News"},
    {"name": "Wired AI",           "url": "https://www.wired.com/feed/tag/ai/latest/rss",                  "category": "News"},
    {"name": "MIT Tech Review",    "url": "https://www.technologyreview.com/feed/",                        "category": "News"},
    {"name": "The Information AI", "url": "https://www.theinformation.com/feed",                           "category": "News"},
    {"name": "Ars Technica AI",    "url": "https://feeds.arstechnica.com/arstechnica/technology-lab",      "category": "News"},
    {"name": "IEEE Spectrum AI",   "url": "https://spectrum.ieee.org/feeds/topic/artificial-intelligence.rss", "category": "News"},
    {"name": "Analytics Vidhya",   "url": "https://www.analyticsvidhya.com/blog/feed/",                    "category": "News"},
    {"name": "KDnuggets",          "url": "https://www.kdnuggets.com/feed",                                "category": "News"},
    {"name": "InfoQ AI",           "url": "https://www.infoq.com/ai-ml-data-eng/rss/",                     "category": "News"},
    {"name": "ZDNet AI",           "url": "https://www.zdnet.com/topic/artificial-intelligence/rss.xml",   "category": "News"},

    # ── Research ─────────────────────────────────────────────────────────────
    {"name": "ArXiv cs.AI",        "url": "https://rss.arxiv.org/rss/cs.AI",                               "category": "Research"},
    {"name": "ArXiv cs.LG",        "url": "https://rss.arxiv.org/rss/cs.LG",                               "category": "Research"},
    {"name": "ArXiv cs.CL",        "url": "https://rss.arxiv.org/rss/cs.CL",                               "category": "Research"},
    {"name": "Papers With Code",   "url": "https://paperswithcode.com/latest.rss",                         "category": "Research"},
    {"name": "Distill.pub",        "url": "https://distill.pub/rss.xml",                                   "category": "Research"},
    {"name": "JMLR",               "url": "https://www.jmlr.org/jmlr.xml",                                 "category": "Research"},

    # ── Engineering / Dev ────────────────────────────────────────────────────
    {"name": "Hacker News",        "url": "https://hnrss.org/frontpage",                                   "category": "Engineering"},
    {"name": "Towards Data Science","url": "https://towardsdatascience.com/feed",                          "category": "Engineering"},
    {"name": "Weights & Biases",   "url": "https://wandb.ai/fully-connected/feed.xml",                    "category": "Engineering"},
    {"name": "ML Mastery",         "url": "https://machinelearningmastery.com/blog/feed/",                 "category": "Engineering"},
    {"name": "fast.ai Blog",       "url": "https://www.fast.ai/atom.xml",                                  "category": "Engineering"},
    {"name": "Lightning AI Blog",  "url": "https://lightning.ai/blog/feed/",                               "category": "Engineering"},
    {"name": "Modal Blog",         "url": "https://modal.com/blog/feed",                                   "category": "Engineering"},
    {"name": "Replicate Blog",     "url": "https://replicate.com/blog/rss",                                "category": "Engineering"},
    {"name": "LangChain Blog",     "url": "https://blog.langchain.dev/rss/",                               "category": "Engineering"},
    {"name": "LlamaIndex Blog",    "url": "https://www.llamaindex.ai/blog/rss.xml",                        "category": "Engineering"},

    # ── Tools & Open Source ──────────────────────────────────────────────────
    {"name": "GitHub Blog",        "url": "https://github.blog/feed/",                                     "category": "Tools"},
    {"name": "Vercel Blog",        "url": "https://vercel.com/blog/rss.xml",                               "category": "Tools"},
    {"name": "Simon Willison",     "url": "https://simonwillison.net/atom/everything/",                    "category": "Tools"},
    {"name": "Lilian Weng Blog",   "url": "https://lilianweng.github.io/index.xml",                        "category": "Tools"},
    {"name": "Sebastian Ruder",    "url": "https://ruder.io/rss/index.rss",                                "category": "Tools"},

    # ── Business / Industry ──────────────────────────────────────────────────
    {"name": "a16z AI",            "url": "https://a16z.com/tag/ai/feed/",                                 "category": "Industry"},
    {"name": "Benedict Evans",     "url": "https://www.ben-evans.com/benedictevans/rss.xml",               "category": "Industry"},
    {"name": "CB Insights AI",     "url": "https://www.cbinsights.com/research/feed/",                     "category": "Industry"},
    {"name": "The Batch (deeplearning.ai)", "url": "https://www.deeplearning.ai/the-batch/feed/",          "category": "Industry"},
    {"name": "Import AI",          "url": "https://importai.substack.com/feed",                            "category": "Industry"},
    {"name": "The Rundown AI",     "url": "https://www.therundown.ai/feed",                                "category": "Industry"},
    {"name": "AI Breakfast",       "url": "https://aibreakfast.beehiiv.com/feed",                          "category": "Industry"},

    # ── Security & Ethics ────────────────────────────────────────────────────
    {"name": "AI Safety Newsletter","url": "https://newsletter.safe.ai/feed",                              "category": "Safety"},
    {"name": "Schneier on Security","url": "https://www.schneier.com/blog/atom.xml",                       "category": "Safety"},
]
