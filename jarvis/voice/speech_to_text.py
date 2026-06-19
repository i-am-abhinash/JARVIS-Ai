import whisper
import numpy as np
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

class SpeechToText:
    def __init__(self):
        self.model = whisper.load_model("tiny")
        self.sample_rate = 16000
        
    def transcribe(self, audio_data: np.ndarray) -> str:
        if len(audio_data) == 0:
            return ""
        
        audio_data = audio_data.astype(np.float32)
        result = self.model.transcribe(audio_data, fp16=False)
        return result["text"].strip()
