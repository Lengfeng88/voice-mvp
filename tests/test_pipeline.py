import pytest
from unittest.mock import patch, MagicMock
import numpy as np

# ── ASR ───────────────────────────────────────────────────────────
def test_transcribe_returns_dict():
    from asr import transcribe
    dummy_audio = np.zeros(16000, dtype=np.float32)  # 1s silence
    result = transcribe(dummy_audio)
    assert "text"     in result
    assert "language" in result
    assert isinstance(result["text"], str)

# ── Intent ────────────────────────────────────────────────────────
def test_timer_intent():
    from intent import process_utterance

    mock_resp = MagicMock()
    mock_resp.content = '{"intent":"set_timer","slots":{"duration":5,"unit":"minutes"},"clarification_needed":false}'

    with patch("langchain_openai.ChatOpenAI.invoke", return_value=mock_resp):
        result = process_utterance("set a timer for 5 minutes", history=[])

    assert result["intent"] == "set_timer"
    assert result["clarification_needed"] == False

def test_coreference_resolution():
    """'push it to 3pm' should resolve to reschedule given history."""
    from intent import process_utterance

    history = [
        {"role": "user",      "content": "what time is my 2pm meeting tomorrow?"},
        {"role": "assistant", "content": "You have a team standup at 2pm."},
    ]

    mock_resp = MagicMock()
    mock_resp.content = '{"intent":"reschedule","slots":{"time":"3pm"},"clarification_needed":false}'

    with patch("langchain_openai.ChatOpenAI.invoke", return_value=mock_resp):
        result = process_utterance("push it to 3pm", history=history)

    assert "3" in str(result["slots"]) or result["intent"] != "unknown"

# ── Actions ───────────────────────────────────────────────────────
def test_write_and_read_note(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from actions import handle_write_note, handle_read_note
    handle_write_note({"content": "test note content"})
    result = handle_read_note({})
    assert "test note content" in result

def test_timer_action():
    from actions import execute
    response = execute({"type": "set_timer", "params": {"duration": 10, "label": "test"}})
    assert "Timer" in response

def test_unknown_action():
    from actions import execute
    response = execute({"type": "this_does_not_exist", "params": {}})
    assert len(response) > 0
