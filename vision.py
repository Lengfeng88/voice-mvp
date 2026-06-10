import cv2
import base64
import numpy as np
from openai import OpenAI

client = OpenAI(
    api_key="ollama",
    base_url="http://localhost:11434/v1"
)

def capture_frame() -> np.ndarray:
    cap = cv2.VideoCapture(0)
    ret, frame = cap.read()
    cap.release()
    if not ret:
        raise RuntimeError("Unable to read from camera")
    return frame

def frame_to_base64(frame: np.ndarray) -> str:
    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buf).decode()

def ask_about_image(question: str, frame: np.ndarray = None) -> str:
    if frame is None:
        frame = capture_frame()
    b64 = frame_to_base64(frame)
    response = client.chat.completions.create(
        model="llava",
        messages=[{
            "role": "user",
            "content": [
                {"type": "image_url",
                 "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                {"type": "text", "text": question}
            ]
        }],
        max_tokens=300,
    )
    return response.choices[0].message.content
