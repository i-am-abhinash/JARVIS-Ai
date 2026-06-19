import pyttsx3
import threading
import queue

class TextToSpeech:
    def __init__(self):
        self.q = queue.Queue()
        self.worker = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker.start()
        
    def _worker_loop(self):
        engine = pyttsx3.init()
        while True:
            text = self.q.get()
            if text is None:
                break
            engine.say(text)
            engine.runAndWait()
            self.q.task_done()
            
    def speak(self, text: str):
        self.q.put(text)
