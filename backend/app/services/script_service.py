import os
import shutil
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.services.tts_service import tts_service
import uuid

class ScriptService:
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-3.5-turbo", 
            api_key=settings.OPENAI_API_KEY if settings.OPENAI_API_KEY else "dummy_key",
            temperature=0.7
        )
        
        self.refine_prompt = ChatPromptTemplate.from_messages([
            ("system", (
                "Ты — профессиональный редактор сценариев для видеоинструкций. "
                "Твоя задача — адаптировать предоставленный текст для закадровой озвучки. "
                "Правила:\n"
                "1. Сделай текст более разговорным и понятным на слух.\n"
                "2. Упрости слишком длинные и сложные предложения.\n"
                "3. Сохрани весь технический смысл, ссылки, названия кнопок и последовательность действий.\n"
                "4. Текст должен звучать естественно, как будто инструктор объясняет это вживую.\n"
                "5. Не добавляй лишних приветствий или вступлений, если их нет в оригинале.\n"
                "6. Используй паузы (можно обозначать многоточием или новыми абзацами) там, где это логично.\n"
                "Верни ТОЛЬКО адаптированный текст сценария."
            )),
            ("human", "{script_text}"),
        ])

    async def refine_script(self, text: str) -> str:
        """
        Refines the script text using LLM for better voice-over.
        """
        if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY == "dummy_key":
            return text  # Return original if no AI is configured
            
        try:
            chain = self.refine_prompt | self.llm
            response = await chain.ainvoke({"script_text": text})
            return response.content
        except Exception as e:
            print(f"Error refining script: {e}")
            return text

    async def save_to_output(self, text: str, audio_filename: str):
        """
        Saves the refined text and the audio file to the output directory.
        """
        output_base = os.path.abspath(os.path.join(os.getcwd(), "..", "output"))
        os.makedirs(output_base, exist_ok=True)
        
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join(output_base, f"script_{session_id}")
        os.makedirs(output_dir, exist_ok=True)
        
        # Save ONLY the finalized text
        with open(os.path.join(output_dir, "final_script.txt"), "w", encoding="utf-8") as f:
            f.write(text)
            
        # Copy audio file from static/audio to output
        src_audio = os.path.join("static", "audio", audio_filename)
        if os.path.exists(src_audio):
            shutil.copy2(src_audio, os.path.join(output_dir, "voice_over.mp3"))
            
        return output_dir

from datetime import datetime
script_service = ScriptService()
