"""
AI Voice Agent - Main Application

IMPORTANT: This module uses cuda_setup to configure GPU libraries before imports.
"""

# Configure CUDA/cuDNN libraries BEFORE any other imports
import cuda_setup  # This MUST be first

import asyncio
import json
import logging
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.services.stt_service import STTService
from app.services.llm_service import LLMService
from app.services.tts_service import TTSService
from app.services.audio_processor import AudioProcessor
from app.services.language_detector import LanguageDetector
from app.models.conversation import ConversationManager
from app.utils.config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AI Voice Agent",
    description="Multilingual AI Voice Agent with Indian Language Support",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
config = Config()
audio_processor = AudioProcessor(config)
language_detector = LanguageDetector(config)
stt_service = STTService(config)
llm_service = LLMService(config)
tts_service = TTSService(config)
conversation_manager = ConversationManager()

# Connection manager for WebSocket connections
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.greeted_clients: set = set()  # Track which clients have been greeted
        
    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client {client_id} connected")
        
    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            self.greeted_clients.discard(client_id)
            logger.info(f"Client {client_id} disconnected")
            
    async def send_personal_message(self, message: dict, client_id: str):
        if client_id in self.active_connections:
            websocket = self.active_connections[client_id]
            await websocket.send_text(json.dumps(message))
    
    def has_been_greeted(self, client_id: str) -> bool:
        return client_id in self.greeted_clients
    
    def mark_as_greeted(self, client_id: str):
        self.greeted_clients.add(client_id)

manager = ConnectionManager()

# Pydantic models
class AudioMessage(BaseModel):
    audio_data: str  # Base64 encoded audio
    session_id: str
    language_hint: Optional[str] = None

class TextMessage(BaseModel):
    text: str
    session_id: str
    language: str = "auto"

class LanguageConfig(BaseModel):
    languages: List[Dict[str, str]]

# API Routes
@app.get("/")
async def root():
    return {"message": "AI Voice Agent API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/languages")
async def get_supported_languages():
    """Get list of supported languages"""
    return {
        "languages": [
            {"code": "hi", "label": "Hindi", "native": "हिन्दी"},
            {"code": "pa", "label": "Punjabi", "native": "ਪੰਜਾਬੀ"},
            {"code": "ta", "label": "Tamil", "native": "தமிழ்"},
            {"code": "bn", "label": "Bengali", "native": "বাংলা"},
            {"code": "en", "label": "English", "native": "English"},
            {"code": "auto", "label": "Auto Detect", "native": "Auto"}
        ]
    }

@app.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...), language: str = "auto"):
    """Transcribe uploaded audio file"""
    try:
        # Read audio file
        audio_data = await file.read()
        
        # Process audio
        processed_audio = await audio_processor.process_audio(audio_data)
        
        # Detect language if auto
        if language == "auto":
            detected_lang = await language_detector.detect_language(processed_audio)
            language = detected_lang
            
        # Transcribe
        transcript = await stt_service.transcribe(processed_audio, language)
        
        return {
            "transcript": transcript,
            "detected_language": language,
            "confidence": 0.95  # Placeholder
        }
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
async def chat_completion(message: TextMessage):
    """Process text message and return response"""
    try:
        # Get LLM response
        response = await llm_service.generate_response(
            message.text, 
            message.language,
            message.session_id
        )
        
        # Generate audio if not English
        if message.language != "en":
            audio_data = await tts_service.synthesize(response, message.language)
            return {
                "text": response,
                "audio": audio_data,
                "language": message.language
            }
        
        return {
            "text": response,
            "language": message.language
        }
    except Exception as e:
        logger.error(f"Chat completion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# WebSocket endpoint for real-time voice interaction
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    
    try:
        while True:
            # Receive messages
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message["type"] == "start_conversation":
                await handle_start_conversation(message, client_id)
            elif message["type"] == "language_greeting":
                await handle_language_greeting(message, client_id)
            elif message["type"] == "audio_stream":
                await handle_audio_stream(message, client_id)
            elif message["type"] == "audio":
                await handle_audio_message(message, client_id)
            elif message["type"] == "text":
                await handle_text_message(message, client_id)
            elif message["type"] == "config":
                await handle_config_message(message, client_id)
                
    except WebSocketDisconnect:
        manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {e}")
        await manager.send_personal_message({
            "type": "error",
            "message": str(e)
        }, client_id)

async def handle_start_conversation(message: dict, client_id: str):
    """Handle conversation start - greet the user"""
    try:
        # Get language from message or use default
        language = message.get("language", "en")
        
        # Check if client already greeted
        if manager.has_been_greeted(client_id):
            logger.info(f"Client {client_id} already greeted, skipping greeting")
            return
        
        # Get localized greeting
        greeting = config.get_greeting(language)
        
        # Send text greeting
        await manager.send_personal_message({
            "type": "response",
            "text": greeting,
            "language": language
        }, client_id)
        
        # Generate and send audio greeting
        try:
            audio_response = await tts_service.synthesize(greeting, language)
            await manager.send_personal_message({
                "type": "audio_response",
                "audio_data": audio_response,  # Changed from "audio" to "audio_data"
                "text": greeting,
                "language": language
            }, client_id)
        except Exception as e:
            logger.error(f"Failed to generate audio greeting: {e}")
        
        # Mark client as greeted
        manager.mark_as_greeted(client_id)
        logger.info(f"Greeted client {client_id} in {language}")
        
    except Exception as e:
        logger.error(f"Error in handle_start_conversation: {e}")
        await manager.send_personal_message({
            "type": "error",
            "message": "Failed to start conversation"
        }, client_id)


async def handle_language_greeting(message: dict, client_id: str):
    """Handle language change - play a sample greeting in the selected language"""
    try:
        # Get language from message
        language = message.get("language", "en")
        
        # Get full greeting message from config (same as start_conversation)
        greeting = config.get_greeting(language)
        
        # Send text greeting as a regular response
        await manager.send_personal_message({
            "type": "response",
            "text": greeting,
            "language": language
        }, client_id)
        
        # Generate and send audio greeting
        try:
            audio_response = await tts_service.synthesize(greeting, language)
            await manager.send_personal_message({
                "type": "audio_response",
                "audio_data": audio_response,  # Changed from "audio" to "audio_data"
                "text": greeting,
                "language": language
            }, client_id)
            logger.info(f"Sent language greeting for {language} to client {client_id}")
        except Exception as e:
            logger.error(f"Failed to generate language greeting: {e}")
        
    except Exception as e:
        logger.error(f"Error in handle_language_greeting: {e}")


async def handle_audio_stream(message: dict, client_id: str):
    """Handle streaming audio chunk for real-time transcription"""
    try:
        # Decode audio chunk
        audio_data = message["audio_data"]
        language_hint = message.get("language", "auto")
        
        # Process audio chunk
        processed_audio = await audio_processor.process_audio_base64(audio_data)
        
        # Quick transcription for live feedback (no full processing)
        # Use faster/simpler transcription for real-time display
        try:
            # Detect language if auto
            if language_hint == "auto":
                language_hint = await language_detector.detect_language(processed_audio)
            
            # Quick transcription (no VAD, faster)
            transcript = await stt_service.transcribe(processed_audio, language_hint)
            
            # Send live transcript update (doesn't add to conversation)
            if transcript and transcript.strip():
                await manager.send_personal_message({
                    "type": "live_transcript",
                    "text": transcript,
                    "language": language_hint
                }, client_id)
        except Exception as e:
            # Silently fail for streaming transcription
            logger.debug(f"Live transcription error: {e}")
        
    except Exception as e:
        logger.error(f"Error in handle_audio_stream: {e}")


async def handle_audio_message(message: dict, client_id: str):
    """Handle incoming audio message"""
    try:
        # Decode audio data
        audio_data = message["audio_data"]
        session_id = message.get("session_id", client_id)
        language_hint = message.get("language", "auto")
        
        # Process audio
        processed_audio = await audio_processor.process_audio_base64(audio_data)
        
        # Send processing status
        await manager.send_personal_message({
            "type": "status",
            "message": "Processing audio..."
        }, client_id)
        
        # Detect language if auto
        detected_language = language_hint
        if language_hint == "auto":
            detected_language = await language_detector.detect_language(processed_audio)
            
        # Send detected language
        await manager.send_personal_message({
            "type": "language_detected",
            "language": detected_language
        }, client_id)
        
        # Transcribe
        transcript = await stt_service.transcribe(processed_audio, detected_language)
        
        # Send transcript
        await manager.send_personal_message({
            "type": "transcript",
            "text": transcript,
            "language": detected_language
        }, client_id)
        
        # Generate LLM response
        response = await llm_service.generate_response(
            transcript, 
            detected_language,
            session_id
        )
        
        # Send text response
        await manager.send_personal_message({
            "type": "response",
            "text": response,
            "language": detected_language
        }, client_id)
        
        # Generate and send audio response
        audio_response = await tts_service.synthesize(response, detected_language)
        await manager.send_personal_message({
            "type": "audio_response",
            "audio_data": audio_response,
            "language": detected_language
        }, client_id)
        
    except Exception as e:
        logger.error(f"Audio processing error: {e}")
        await manager.send_personal_message({
            "type": "error",
            "message": f"Error processing audio: {str(e)}"
        }, client_id)

async def handle_text_message(message: dict, client_id: str):
    """Handle incoming text message"""
    try:
        text = message["text"]
        language = message.get("language", "auto")
        session_id = message.get("session_id", client_id)
        
        # Detect language if auto
        if language == "auto":
            language = await language_detector.detect_text_language(text)
            
        # Generate response
        response = await llm_service.generate_response(text, language, session_id)
        
        # Send response
        await manager.send_personal_message({
            "type": "response",
            "text": response,
            "language": language
        }, client_id)
        
        # Generate audio if requested
        if message.get("generate_audio", True):
            audio_response = await tts_service.synthesize(response, language)
            await manager.send_personal_message({
                "type": "audio_response",
                "audio_data": audio_response,
                "language": language
            }, client_id)
            
    except Exception as e:
        logger.error(f"Text processing error: {e}")
        await manager.send_personal_message({
            "type": "error",
            "message": f"Error processing text: {str(e)}"
        }, client_id)

async def handle_config_message(message: dict, client_id: str):
    """Handle configuration updates"""
    try:
        config_type = message.get("config_type")
        
        if config_type == "language_preference":
            # Store user language preference
            conversation_manager.set_language_preference(
                client_id, 
                message.get("language", "auto")
            )
            
        await manager.send_personal_message({
            "type": "config_updated",
            "message": "Configuration updated successfully"
        }, client_id)
        
    except Exception as e:
        logger.error(f"Config update error: {e}")
        await manager.send_personal_message({
            "type": "error",
            "message": f"Error updating config: {str(e)}"
        }, client_id)

if __name__ == "__main__":
    import uvicorn
    
    # CUDA/cuDNN libraries already configured by cuda_setup module
    logger.info("Starting AI Voice Agent server...")
    
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=True,
        log_level="info"
    )