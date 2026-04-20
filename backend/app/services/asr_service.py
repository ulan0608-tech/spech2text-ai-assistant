import os
from faster_whisper import WhisperModel
import io

class ASRService:
    def __init__(self, model_size="base"):
        # Use CPU by default for broader compatibility, but can be changed to "cuda"
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")

    async def transcribe(self, audio_file) -> str:
        """
        Transcribes audio from a file-like object or path.
        """
        # Enable VAD (Voice Activity Detection) to ignore silence and speed up
        segments, info = self.model.transcribe(
            audio_file, 
            beam_size=1,        # Faster than default beam_size=5
            vad_filter=True,    # Filter out silence
            vad_parameters=dict(min_silence_duration_ms=500)
        )
        
        text = " ".join([segment.text for segment in segments])
        return text.strip()

# Singleton instance
asr_service = ASRService()
