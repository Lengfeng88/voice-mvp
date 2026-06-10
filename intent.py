from typing import TypedDict, Annotated, Optional
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import json
from config import LLM_MODEL, OPENAI_API_KEY

# ── 1. dialogue state definition ────────────────────────────────────────────────
class ConversationState(TypedDict):
    # input
    transcript: str
    # dialogue history（for co-reference resolution）
    history: list[dict]
    # current turn parsing result
    intent: Optional[str]
    slots: Optional[dict]
    clarification_needed: bool
    clarification_question: Optional[str]
    # final executable command
    action: Optional[dict]


# ── 2. LLM example ────────────────────────────────────────────────────
llm = ChatOpenAI(model="deepseek-chat", temperature=0)

SYSTEM_PROMPT = """You are an intent parser for a voice assistant. 
Given a user utterance and conversation history, extract:
1. intent: one of [set_timer, search_web, write_note, read_note, 
                   play_music, answer_question, look_at_camera, unknown]
2. slots: relevant parameters (e.g. duration, query, content)
3. clarification_needed: true if the utterance is ambiguous
4. clarification_question: if needed, what to ask the user

Resolve co-references using conversation history.
Examples:
- "push it to 3pm" after discussing a meeting → intent=reschedule_meeting, slots={time:"15:00"}
- "what did I just say?" → co-reference to history

Respond ONLY with valid JSON, no markdown, no explanation.
Schema: {"intent": str, "slots": dict, "clarification_needed": bool, "clarification_question": str|null}
"""


# ── 3. graph node definition ──────────────────────────────────────────────────
def parse_intent(state: ConversationState) -> ConversationState:
    """invoke LLM inten parsing and slot。"""
    history_text = "\n".join(
        f"{m['role']}: {m['content']}"
        for m in state["history"][-6:]  # last 3 turns
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"""
History:
{history_text or "(none)"}

Current utterance: "{state['transcript']}"

Extract intent and slots:"""),
    ]

    response = llm.invoke(messages)

    try:
        # strip markdown fences if present
        raw = response.content.strip().strip("```json").strip("```").strip()
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {
            "intent": "unknown",
            "slots": {},
            "clarification_needed": False,
            "clarification_question": None,
        }

    return {
        **state,
        "intent": parsed.get("intent", "unknown"),
        "slots": parsed.get("slots", {}),
        "clarification_needed": parsed.get("clarification_needed", False),
        "clarification_question": parsed.get("clarification_question"),
    }


def build_action(state: ConversationState) -> ConversationState:
    """Turn intent + slots into action dict"""
    action = {
        "type": state["intent"],
        "params": state["slots"],
    }
    return {**state, "action": action}


def needs_clarification(state: ConversationState) -> str:
    """Routing: if classification needed → ask_user, otherwise → execute"""
    return "ask" if state["clarification_needed"] else "execute"


# ── 4. set up LangGraph ─────────────────────────────────────────────
def build_intent_graph() -> StateGraph:
    g = StateGraph(ConversationState)

    g.add_node("parse",   parse_intent)
    g.add_node("build",   build_action)

    g.set_entry_point("parse")

    g.add_conditional_edges(
        "parse",
        needs_clarification,
        {"ask": END, "execute": "build"},
    )
    g.add_edge("build", END)

    return g.compile()


# ── 5. external API ────────────────────────────────────────────────────
_graph = None

def process_utterance(transcript: str, history: list[dict]) -> dict:
    """
    Input: transcript + conversation history
    Output: {intent, slots, clarification_needed, clarification_question, action}
    """
    global _graph
    if _graph is None:
        _graph = build_intent_graph()

    initial_state: ConversationState = {
        "transcript": transcript,
        "history": history,
        "intent": None,
        "slots": None,
        "clarification_needed": False,
        "clarification_question": None,
        "action": None,
    }

    result = _graph.invoke(initial_state)
    return result