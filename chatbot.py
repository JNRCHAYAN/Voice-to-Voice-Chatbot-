
from typing import Dict, Tuple, List
from tools import ddg_search

def normalize(text: str) -> str:
    return " ".join(text.lower().strip().split())

def faq_lookup(user_text: str, faq: Dict[str, str]) -> Tuple[bool, str]:
    """
    Simple exact/normalized match; can expand to fuzzy.
    """
    qn = normalize(user_text)
    for k, v in faq.items():
        if normalize(k) == qn:
            return True, v
    return False, ""

def default_chat_reply(user_text: str) -> str:
    return (
        "Thanks! I heard: "
        + user_text
        + ". If you'd like, say 'search:' followed by a topic to fetch fresh info."
    )

def route(user_text: str, faq: Dict[str, str]) -> str:
    # 1) FAQ exact
    matched, answer = faq_lookup(user_text, faq)
    if matched:
        return answer

    # 2) Web search if user asks (prefix: search: ...)
    if user_text.strip().lower().startswith("search:"):
        query = user_text.split(":", 1)[-1].strip()
        if not query:
            return "Please provide a search query after 'search:'"
        snippets = ddg_search(query, max_results=5)
        return "\n\n".join("• " + s for s in snippets)

    # 3) Default reply
    return default_chat_reply(user_text)
