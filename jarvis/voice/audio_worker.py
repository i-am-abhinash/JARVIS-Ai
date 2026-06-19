from PyQt6.QtCore import QThread, pyqtSignal
import sounddevice as sd
import numpy as np
import time

class AudioWorker(QThread):
    # This uses a QThread worker, NOT raw asyncio running alongside Qt's event loop.
    # This prevents UI freezing and event loop conflicts.
    transcription_ready = pyqtSignal(str)
    
    def __init__(self, stt_engine):
        super().__init__()
        self.stt_engine = stt_engine
        self.recording = False
        self.audio_frames = []
        self.sample_rate = 16000
        
    def start_recording(self):
        if not self.isRunning():
            self.recording = True
            self.audio_frames = []
            self.start()
        
    def stop_recording(self):
        self.recording = False
        
    def run(self):
        def callback(indata, frames, time_info, status):
            if self.recording:
                self.audio_frames.append(indata.copy())

        with sd.InputStream(samplerate=self.sample_rate, channels=1, callback=callback):
            while self.recording:
                time.sleep(0.1)
                
        if self.audio_frames:
            audio_data = np.concatenate(self.audio_frames, axis=0).flatten()
            text = self.stt_engine.transcribe(audio_data)
            if text:
                self.transcription_ready.emit(text)
