import edge_tts
import uuid
import os

class TTSService:
    def __init__(self, output_dir="static/audio"):
        self.output_dir = output_dir
        self.default_voice = "ru-RU-SvetlanaNeural"
        
        # Available Neural voices for Russian
        self.supported_voices = [
            {"id": "ru-RU-SvetlanaNeural", "name": "Светлана (Женский)", "gender": "Female"},
            {"id": "ru-RU-DmitryNeural", "name": "Дмитрий (Мужской)", "gender": "Male"}
        ]
        
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)

    def get_available_voices(self):
        """Returns the list of voices for UI."""
        return self.supported_voices

    async def synthesize(self, text: str, voice_id: str = None) -> str:
        """
        Synthesizes text to speech and returns the path to the generated file.
        """
        filename = f"{uuid.uuid4()}.mp3"
        filepath = os.path.join(self.output_dir, filename)
        
        # Validate voice_id or use default
        selected_voice = self.default_voice
        if voice_id and any(v["id"] == voice_id for v in self.supported_voices):
            selected_voice = voice_id
        
        communicate = edge_tts.Communicate(text, selected_voice)
        await communicate.save(filepath)
        
        return filename

# Singleton instance
tts_service = TTSService()
