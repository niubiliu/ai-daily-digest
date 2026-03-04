"""
RSS Sources — 按分类组织
GitHub Trending 单独通过爬虫获取，不在此列表中
"""

RSS_SOURCES = [
    # ── 大厂动态 & 新模型发布 ────────────────────────────────────────────────
    {"name": "OpenAI Blog",         "url": "https://openai.com/blog/rss.xml",                                "category": "大厂动态"},
    {"name": "Anthropic Blog",      "url": "https://www.anthropic.com/rss.xml",                              "category": "大厂动态"},
    {"name": "Google DeepMind",     "url": "https://deepmind.google/blog/rss.xml",                           "category": "大厂动态"},
    {"name": "Google AI Blog",      "url": "https://blog.research.google/feeds/posts/default",               "category": "大厂动态"},
    {"name": "Meta AI",             "url": "https://ai.meta.com/blog/feed/",                                 "category": "大厂动态"},
    {"name": "Microsoft Research",  "url": "https://www.microsoft.com/en-us/research/feed/",                 "category": "大厂动态"},
    {"name": "HuggingFace Blog",    "url": "https://huggingface.co/blog/feed.xml",                           "category": "大厂动态"},
    {"name": "Mistral AI",          "url": "https://mistral.ai/news/rss.xml",                                "category": "大厂动态"},
    {"name": "Cohere Blog",         "url": "https://cohere.com/blog/rss",                                    "category": "大厂动态"},
    {"name": "NVIDIA Blog AI",      "url": "https://blogs.nvidia.com/feed/",                                 "category": "大厂动态"},
    {"name": "AWS ML Blog",         "url": "https://aws.amazon.com/blogs/machine-learning/feed/",            "category": "大厂动态"},
    {"name": "Apple ML Research",   "url": "https://machinelearning.apple.com/rss/articles.rss",             "category": "大厂动态"},

    # ── arXiv 精选（LLM / Agent / RAG / Reasoning）────────────────────────
    # 注：fetch 时会按关键词过滤，只保留相关论文
    {"name": "ArXiv cs.AI",         "url": "https://rss.arxiv.org/rss/cs.AI",                                "category": "arXiv精选"},
    {"name": "ArXiv cs.LG",         "url": "https://rss.arxiv.org/rss/cs.LG",                                "category": "arXiv精选"},
    {"name": "ArXiv cs.CL",         "url": "https://rss.arxiv.org/rss/cs.CL",                                "category": "arXiv精选"},

    # ── AI 产品 & 新工具 ────────────────────────────────────────────────────
    {"name": "LangChain Blog",      "url": "https://blog.langchain.dev/rss/",                                "category": "AI产品工具"},
    {"name": "LlamaIndex Blog",     "url": "https://www.llamaindex.ai/blog/rss.xml",                         "category": "AI产品工具"},
    {"name": "Simon Willison",      "url": "https://simonwillison.net/atom/everything/",                     "category": "AI产品工具"},
    {"name": "Replicate Blog",      "url": "https://replicate.com/blog/rss",                                 "category": "AI产品工具"},
    {"name": "Modal Blog",          "url": "https://modal.com/blog/feed",                                    "category": "AI产品工具"},
    {"name": "Weights & Biases",    "url": "https://wandb.ai/fully-connected/feed.xml",                     "category": "AI产品工具"},
    {"name": "Papers With Code",    "url": "https://paperswithcode.com/latest.rss",                          "category": "AI产品工具"},
    {"name": "Vercel Blog",         "url": "https://vercel.com/blog/rss.xml",                                "category": "AI产品工具"},
    {"name": "Together AI",         "url": "https://www.together.ai/blog/rss.xml",                           "category": "AI产品工具"},
    {"name": "Lightning AI",        "url": "https://lightning.ai/blog/feed/",                                "category": "AI产品工具"},

    # ── AI 行业资讯 ─────────────────────────────────────────────────────────
    {"name": "TechCrunch AI",       "url": "https://techcrunch.com/category/artificial-intelligence/feed/",  "category": "行业资讯"},
    {"name": "VentureBeat AI",      "url": "https://venturebeat.com/category/ai/feed/",                      "category": "行业资讯"},
    {"name": "The Verge AI",        "url": "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml","category": "行业资讯"},
    {"name": "MIT Tech Review",     "url": "https://www.technologyreview.com/feed/",                         "category": "行业资讯"},
    {"name": "Wired AI",            "url": "https://www.wired.com/feed/tag/ai/latest/rss",                   "category": "行业资讯"},
    {"name": "Ars Technica",        "url": "https://feeds.arstechnica.com/arstechnica/technology-lab",       "category": "行业资讯"},
    {"name": "IEEE Spectrum AI",    "url": "https://spectrum.ieee.org/feeds/topic/artificial-intelligence.rss","category": "行业资讯"},
    {"name": "The Batch",           "url": "https://www.deeplearning.ai/the-batch/feed/",                    "category": "行业资讯"},
    {"name": "Import AI",           "url": "https://importai.substack.com/feed",                             "category": "行业资讯"},
    {"name": "Hacker News",         "url": "https://hnrss.org/frontpage",                                    "category": "行业资讯"},
    {"name": "a16z AI",             "url": "https://a16z.com/tag/ai/feed/",                                  "category": "行业资讯"},

    # ── 中国 AI 动态 ─────────────────────────────────────────────────────────
    # 直接 RSS
    {"name": "量子位",              "url": "https://www.qbitai.com/feed",                                    "category": "中国AI动态"},
    {"name": "机器之心",            "url": "https://www.jiqizhixin.com/rss",                                  "category": "中国AI动态"},
    {"name": "新智元",              "url": "https://rsshub.app/xinzhiyuan/ai",                               "category": "中国AI动态"},
    # RSSHub 转换源
    {"name": "36氪AI",              "url": "https://rsshub.app/36kr/news/category/20",                       "category": "中国AI动态"},
    {"name": "知乎AI话题",          "url": "https://rsshub.app/zhihu/topic/19554300",                        "category": "中国AI动态"},
    {"name": "少数派AI",            "url": "https://rsshub.app/sspai/tag/AI",                                "category": "中国AI动态"},
    {"name": "CSDN AI",             "url": "https://rsshub.app/csdn/blog/nav/ai",                            "category": "中国AI动态"},
    {"name": "InfoQ中文",           "url": "https://www.infoq.cn/feed",                                      "category": "中国AI动态"},
]

# arXiv 过滤关键词（标题含任一词才保留）
ARXIV_KEYWORDS = [
    "llm", "large language model", "language model",
    "agent", "multi-agent", "agentic",
    "rag", "retrieval-augmented", "retrieval augmented",
    "reasoning", "chain-of-thought", "chain of thought",
    "fine-tun", "instruction tun", "alignment", "rlhf",
    "prompt", "in-context learning", "few-shot",
    "hallucination", "benchmark", "evaluation",
    "multimodal", "vision language", "vlm",
    "gpt", "llama", "gemini", "claude", "qwen", "deepseek", "mistral",
    "transformer", "attention",
]

# GitHub Trending AI 关键词过滤（爬取后筛选 AI 相关仓库）
GITHUB_AI_KEYWORDS = [
    "ai", "llm", "gpt", "model", "neural", "ml", "deep learning",
    "machine learning", "agent", "rag", "embedding", "inference",
    "diffusion", "transformer", "nlp", "vision", "chatbot",
    "fine-tun", "dataset", "benchmark", "openai", "langchain",
]
