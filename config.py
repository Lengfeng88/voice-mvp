import os
from dotenv import load_dotenv

load_dotenv()

# ASR
WHISPER_MODEL  = "medium"      # tiny/base/small/medium/large-v3
WHISPER_DEVICE = "cuda"        # RTX 4080
WHISPER_DTYPE  = "float16"

# LLM (intent engine)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
LLM_MODEL = "deepseek-chat"

# TTS
TTS_VOICE = "en-US-AriaNeural"  # edge-tts supported voices
TTS_RATE  = "+10%"              # speech rate adjustment

# Audio capture
SAMPLE_RATE   = 16000
CHANNELS      = 1
CHUNK_SECONDS = 5       # max recording time(push-to-talk)