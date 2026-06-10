# voice-mvp

A local multimodal voice assistant built with faster-whisper, LangGraph, and LLaVA. Speak a command, get a spoken reply — no cloud ASR, no cloud vision.

## Demo

```
[ Press Enter to speak ]
Recording 5.0s... speak now
You said: Set a timer for 5 minutes
Intent: set_timer  Slots: {'duration': 300, 'label': 'Timer'}
Assistant: Timer set for 5m 0s.

[ Press Enter to speak ]
Recording 5.0s... speak now
You said: What do you see?
Intent: look_at_camera  Slots: {}
Assistant: I can see a person holding up a smartphone in front of a mirror.
```

## Architecture

```
User speaks
    │  16kHz audio
    ▼
Layer 1 — ASR          asr.py
faster-whisper (medium), FP16, VAD filter
    │  raw transcript
    ▼
Layer 2 — Intent       intent.py
LangGraph + DeepSeek: co-reference → intent → slot fill → action
    │  structured intent
    ▼
Layer 3 — Action       actions.py
tool dispatch: timer / search / note / answer / look_at_camera
    │  text response
    ▼
Layer 4 — TTS          tts.py
edge-tts → streams audio out
    │
User hears reply

Multimodal (optional)
vision.py — OpenCV capture → LLaVA (local, ollama)
```

## Stack

| Layer | Library | Notes |
|---|---|---|
| ASR | faster-whisper | medium model, CUDA FP16 |
| Intent | LangGraph + langchain-openai | DeepSeek-chat as LLM backend |
| TTS | edge-tts | Microsoft neural voices, free |
| Vision | OpenCV + LLaVA via ollama | fully local, no API needed |

## Requirements

- Python 3.10+
- CUDA GPU (tested on RTX 4080)
- [ollama](https://ollama.com) with `llava` model (for vision)

## Setup

```bash
git clone https://github.com/Lengfeng88/voice-mvp
cd voice-mvp

conda create -n voice_mvp python=3.10
conda activate voice_mvp

pip install -r requirements.txt

# copy and fill in your API key (DeepSeek works)
cp .env.example .env
```

`.env`:
```
OPENAI_API_KEY=sk-your-key
OPENAI_BASE_URL=https://api.deepseek.com
```

For vision support:
```bash
ollama pull llava
ollama serve
```

## Run

```bash
python main.py
```

Press Enter to record, speak, get a reply. Ctrl+C to quit.

## Test

```bash
pytest tests/ -v
```

6 tests covering ASR contract, intent parsing (mocked), note read/write, timer dispatch, and unknown action fallback.

## Intents

| Intent | Example utterance |
|---|---|
| `set_timer` | "set a timer for 5 minutes" |
| `search_web` | "search for the weather today" |
| `write_note` | "remember to buy milk" |
| `read_note` | "what did I write down?" |
| `answer_question` | "how are you" |
| `look_at_camera` | "what do you see" / "what is this" |
| `unknown` | anything else → graceful fallback |

## Known issues

- Whisper occasionally hallucinates on silence — mitigated with `no_speech_threshold=0.6` and `condition_on_previous_text=False`
- DeepSeek intent parsing adds ~1s latency per turn
- LLaVA first inference is slow (~10s); subsequent calls are faster

## What I learned

- `conftest.py` in project root fixes `ModuleNotFoundError` in pytest by adding root to `sys.path`
- Pydantic models block `patch("module.instance.method")` — patch the class method instead: `patch("langchain_openai.ChatOpenAI.invoke")`
- Whisper hallucinations come from training data artifacts — "请不吝点赞订阅" and "Thanks for watching" are high-frequency subtitles in the training set
- sounddevice defaults to pipewire which may not route to the physical mic — specify `device=` explicitly
- LLaVA 7B misses small objects at low resolution; 13B is noticeably better
