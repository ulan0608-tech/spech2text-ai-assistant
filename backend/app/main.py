from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import shutil
import uuid

from app.config import settings
from app.services.asr_service import asr_service
from app.services.tts_service import tts_service
from app.services.agent_service import agent_service
from app.services.script_service import script_service
import datetime

app = FastAPI(title=settings.PROJECT_NAME)

# Ensure static directory exists
os.makedirs("static/audio", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("voice-assistant")

@app.middleware("http")
async def log_requests(request, call_next):
    logger.info(f"Request: {request.method} {request.url}")
    response = await call_next(request)
    logger.info(f"Response: {response.status_code}")
    return response

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}

@app.post("/api/voice")
async def process_voice(audio: UploadFile = File(...)):
    temp_filename = f"temp_{uuid.uuid4()}.webm"
    logger.info(f"Processing voice request, temp file: {temp_filename}")
    
    try:
        with open(temp_filename, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)
        
        # 2. Transcription (ASR)
        logger.info("Starting transcription...")
        transcription = await asr_service.transcribe(temp_filename)
        logger.info(f"Transcription complete: {transcription}")
        
        if not transcription:
            return {"transcription": "", "response_text": "Извините, я не смог разобрать вашу речь. Попробуйте еще раз.", "audio_url": None}

        # 3. Agent Response
        logger.info("Starting agent processing...")
        response_text = await agent_service.get_response(transcription)
        logger.info(f"Agent response: {response_text}")
        
        # 4. Synthesis (TTS)
        logger.info("Starting synthesis...")
        audio_filename = await tts_service.synthesize(response_text)
        logger.info(f"Synthesis complete: {audio_filename}")
        
        return {
            "transcription": transcription,
            "response_text": response_text,
            "audio_url": f"/static/audio/{audio_filename}"
        }
    except Exception as e:
        logger.error(f"Error processing voice: {str(e)}", exc_info=True)
        return {"error": str(e), "response_text": "Произошла техническая ошибка. Пожалуйста, попробуйте позже."}
    finally:
        if os.path.exists(temp_filename):
            os.remove(temp_filename)
            logger.info(f"Cleaned up temp file: {temp_filename}")

# Script Processing Endpoints
@app.post("/api/scripts/upload")
async def upload_script(file: UploadFile = File(...)):
    """Uploads a script, saves to input folder, and returns content."""
    input_dir = os.path.abspath(os.path.join(os.getcwd(), "..", "input"))
    os.makedirs(input_dir, exist_ok=True)
    
    file_path = os.path.join(input_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    return {"filename": file.filename, "content": content}

@app.get("/api/tts/voices")
async def get_voices():
    """Returns available voices."""
    return tts_service.get_available_voices()

@app.post("/api/scripts/process")
async def process_script(data: dict):
    """Refines script text and generates voice-over."""
    text = data.get("text")
    voice_id = data.get("voice_id")
    
    if not text:
        return {"error": "No text provided"}
    
    # Check if we should refine or use provided text
    # In the new UI, 'text' might already be the refined/edited version
    # If refined_text is not in data, we refine it first
    refined_text = data.get("refined_text")
    if not refined_text:
        logger.info("Refining script...")
        refined_text = await script_service.refine_script(text)
    else:
        logger.info("Using provided (possibly edited) text...")
    
    logger.info(f"Synthesizing script with voice {voice_id}...")
    audio_filename = await tts_service.synthesize(refined_text, voice_id)
    
    logger.info("Saving results to output...")
    output_path = await script_service.save_to_output(refined_text, audio_filename)
    
    return {
        "original_text": text,
        "refined_text": refined_text,
        "audio_url": f"/static/audio/{audio_filename}",
        "output_path": output_path
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
