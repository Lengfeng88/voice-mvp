import time
import threading
import webbrowser
from datetime import datetime
from typing import Optional


# ── registry：intent → handler ───────────────────────────────────────
_handlers = {}

def register(intent_name: str):
    def decorator(fn):
        _handlers[intent_name] = fn
        return fn
    return decorator


# ── intent handlers ───────────────────────────────────────────────
@register("set_timer")
def handle_timer(params: dict) -> str:
    duration = params.get("duration", 60)  # seconds
    label    = params.get("label", "Timer")

    # non-blocking timer
    def _ring():
        time.sleep(float(duration))
        print(f"\n {label} done!")

    threading.Thread(target=_ring, daemon=True).start()
    mins = int(duration) // 60
    secs = int(duration) % 60
    return f"Timer set for {mins}m {secs}s." if mins else f"Timer set for {secs} seconds."


@register("search_web")
def handle_search(params: dict) -> str:
    query = params.get("query", "")
    if not query:
        return "I didn't catch what to search for."
    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    webbrowser.open(url)
    return f"Opening search for: {query}"


@register("write_note")
def handle_write_note(params: dict) -> str:
    content   = params.get("content", "")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open("notes.txt", "a") as f:
        f.write(f"[{timestamp}] {content}\n")
    return f"Note saved: {content[:60]}{'...' if len(content) > 60 else ''}"


@register("read_note")
def handle_read_note(params: dict) -> str:
    try:
        with open("notes.txt", "r") as f:
            lines = f.readlines()
        if not lines:
            return "No notes yet."
        # return last 3 turns
        recent = lines[-3:]
        return "Your recent notes: " + "; ".join(l.strip() for l in recent)
    except FileNotFoundError:
        return "No notes yet."


@register("answer_question")
def handle_question(params: dict) -> str:
    # fallback: pass the query to LLM
    from langchain_openai import ChatOpenAI
    from config import LLM_MODEL, OPENAI_API_KEY
    question = (params.get("question") or params.get("query") or params.get("transcript") or "")
    if not question:
        return "I'm not sure what you're asking."
    llm = ChatOpenAI(model=LLM_MODEL, api_key=OPENAI_API_KEY, temperature=0.3)
    resp = llm.invoke(question)
    return resp.content

@register("look_at_camera")
def handle_vision(params: dict) -> str:
    from vision import ask_about_image
    question = (params.get("question")
                or params.get("transcript")
                or "What do you see? Be brief.")
    try:
        return ask_about_image(question)
    except Exception as e:
        return f"Camera Error：{e}"
    
@register("unknown")
def handle_unknown(params: dict) -> str:
    return "Sorry, I didn't understand that. Could you rephrase?"


# ── unified dispatch entry  ───────────────────────────────────────────────────
def execute(action: Optional[dict]) -> str:
    if action is None:
        return "I didn't catch a clear command."

    intent  = action.get("type", "unknown")
    params  = action.get("params", {})
    handler = _handlers.get(intent, _handlers["unknown"])

    try:
        return handler(params)
    except Exception as e:
        return f"Something went wrong: {str(e)}"