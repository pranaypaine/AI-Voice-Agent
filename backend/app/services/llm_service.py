import asyncio
import logging
import json
from typing import Dict, List, Optional
import requests
import aiohttp
from datetime import datetime

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self, config):
        self.config = config
        self.ollama_host = config.llm_config["ollama_host"]
        self.default_model = config.llm_config["default_model"]
        self.indic_model = config.llm_config["indic_model"]
        self.max_tokens = config.llm_config["max_tokens"]
        self.temperature = config.llm_config["temperature"]
        
        # Conversation history storage
        self.conversations = {}
        
        # Language-specific system prompts
        self.system_prompts = {
            "hi": """आप एक सहायक AI असिस्टेंट हैं। आपको हिंदी में स्पष्ट, उपयोगी और दोस्ताना उत्तर देने हैं। 
            उपयोगकर्ता के सवालों का सीधा और संक्षिप्त जवाब दें। यदि आपको कोई बात समझ नहीं आती तो विनम्रता से स्पष्टीकरण मांगें।""",
            
            "pa": """ਤੁਸੀਂ ਇੱਕ ਸਹਾਇਕ AI ਸਹਾਇਕ ਹੋ। ਤੁਹਾਨੂੰ ਪੰਜਾਬੀ ਵਿੱਚ ਸਪੱਸ਼ਟ, ਉਪਯੋਗੀ ਅਤੇ ਦੋਸਤਾਨਾ ਜਵਾਬ ਦੇਣੇ ਹਨ।
            ਉਪਭੋਗਤਾ ਦੇ ਸਵਾਲਾਂ ਦਾ ਸਿੱਧਾ ਅਤੇ ਸੰਖੇਪ ਜਵਾਬ ਦਿਓ। ਜੇ ਤੁਹਾਨੂੰ ਕੋਈ ਗੱਲ ਸਮਝ ਨਹੀਂ ਆਉਂਦੀ ਤਾਂ ਨਿਮਰਤਾ ਨਾਲ ਸਪੱਸ਼ਟੀਕਰਨ ਮੰਗੋ।""",
            
            "ta": """நீங்கள் ஒரு உதவியாளர் AI உதவியாளர் ஆவீர்கள். தமிழில் தெளிவான, பயனுள்ள மற்றும் நட்பான பதில்களை அளிக்க வேண்டும்।
            பயனர் கேள்விகளுக்கு நேரடியான மற்றும் சுருக்கமான பதில்களை வழங்கவும். ஏதேனும் புரியவில்லை என்றால் பணிவுடன் தெளிவுபடுத்தல் கேளுங்கள்।""",
            
            "bn": """আপনি একজন সহায়ক AI সহায়ক। আপনাকে বাংলায় স্পষ্ট, উপকারী এবং বন্ধুত্বপূর্ণ উত্তর দিতে হবে।
            ব্যবহারকারীর প্রশ্নের সরাসরি এবং সংক্ষিপ্ত উত্তর দিন। কিছু বুঝতে না পারলে বিনয়ের সাথে স্পষ্টীকরণ চান।""",
            
            "en": """You are a helpful AI assistant. Provide clear, useful, and friendly responses in English.
            Give direct and concise answers to user questions. If you don't understand something, politely ask for clarification."""
        }
    
    async def generate_response(self, user_input: str, language: str = "en", session_id: str = None) -> str:
        """Generate response using appropriate LLM"""
        try:
            # Get conversation history
            conversation = self._get_conversation(session_id)
            
            # Choose model based on language
            model = self._select_model(language)
            
            # Build prompt with context
            prompt = self._build_prompt(user_input, language, conversation)
            
            # Generate response
            response = await self._call_ollama(prompt, model, language)
            
            # Update conversation history
            self._update_conversation(session_id, user_input, response, language)
            
            return response
            
        except Exception as e:
            logger.error(f"LLM response generation failed: {e}")
            return self._get_fallback_response(language)
    
    def _select_model(self, language: str) -> str:
        """Select appropriate model based on language"""
        indic_languages = ["hi", "pa", "ta", "bn"]
        
        if language in indic_languages:
            # Try to use Indic model if available
            return self.indic_model
        else:
            return self.default_model
    
    def _build_prompt(self, user_input: str, language: str, conversation: List[Dict]) -> str:
        """Build prompt with system message and conversation history"""
        try:
            # Get system prompt for language
            system_prompt = self.system_prompts.get(language, self.system_prompts["en"])
            
            # Build conversation context
            messages = [{"role": "system", "content": system_prompt}]
            
            # Add conversation history (last 5 exchanges to keep context manageable)
            for exchange in conversation[-5:]:
                messages.append({"role": "user", "content": exchange["user"]})
                messages.append({"role": "assistant", "content": exchange["assistant"]})
            
            # Add current user input
            messages.append({"role": "user", "content": user_input})
            
            # Format for Ollama
            formatted_prompt = self._format_messages_for_ollama(messages)
            
            return formatted_prompt
            
        except Exception as e:
            logger.error(f"Prompt building failed: {e}")
            return user_input
    
    def _format_messages_for_ollama(self, messages: List[Dict]) -> str:
        """Format messages for Ollama API"""
        formatted = ""
        
        for message in messages:
            role = message["role"]
            content = message["content"]
            
            if role == "system":
                formatted += f"System: {content}\n\n"
            elif role == "user":
                formatted += f"User: {content}\n"
            elif role == "assistant":
                formatted += f"Assistant: {content}\n\n"
        
        formatted += "Assistant: "
        return formatted
    
    async def _call_ollama(self, prompt: str, model: str, language: str) -> str:
        """Call Ollama API"""
        try:
            url = f"{self.ollama_host}/api/generate"
            
            payload = {
                "model": model,
                "prompt": prompt,
                "options": {
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens,
                    "top_p": 0.9,
                    "top_k": 40,
                    "repeat_penalty": 1.1,
                    "stop": ["User:", "Human:", "\n\nUser:", "\n\nHuman:"]
                },
                "stream": False
            }
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        result = await response.json()
                        generated_text = result.get("response", "").strip()
                        
                        # Clean up the response
                        cleaned_response = self._clean_response(generated_text, language)
                        
                        logger.info(f"LLM response ({language}): {cleaned_response[:100]}...")
                        return cleaned_response
                    else:
                        logger.error(f"Ollama API error: {response.status}")
                        return self._get_fallback_response(language)
            
        except asyncio.TimeoutError:
            logger.error("Ollama API timeout")
            return self._get_fallback_response(language)
        except Exception as e:
            logger.error(f"Ollama API call failed: {e}")
            return self._get_fallback_response(language)
    
    def _clean_response(self, response: str, language: str) -> str:
        """Clean and post-process LLM response"""
        try:
            # Remove any unwanted prefixes/suffixes
            prefixes_to_remove = ["Assistant:", "AI:", "Bot:", "Response:"]
            
            for prefix in prefixes_to_remove:
                if response.startswith(prefix):
                    response = response[len(prefix):].strip()
            
            # Remove any trailing assistant markers
            response = response.split("User:")[0].strip()
            response = response.split("Human:")[0].strip()
            
            # Ensure response is not empty
            if not response:
                return self._get_fallback_response(language)
            
            return response
            
        except Exception as e:
            logger.error(f"Response cleaning failed: {e}")
            return response
    
    def _get_fallback_response(self, language: str) -> str:
        """Get fallback response when LLM fails"""
        fallbacks = {
            "hi": "मुझे खुशी होगी आपकी मदद करने में। कृपया अपना सवाल दोहराएं।",
            "pa": "ਮੈਂ ਤੁਹਾਡੀ ਮਦਦ ਕਰਨ ਵਿੱਚ ਖੁਸ਼ ਹਾਂ। ਕਿਰਪਾ ਕਰਕੇ ਆਪਣਾ ਸਵਾਲ ਦੁਹਰਾਓ।",
            "ta": "உங்களுக்கு உதவ மகிழ்ச்சி அடைகிறேன். தயவுசெய்து உங்கள் கேள்வியை மீண்டும் கேளுங்கள்।",
            "bn": "আমি আপনাকে সাহায্য করতে খুশি। দয়া করে আপনার প্রশ্ন আবার করুন।",
            "en": "I'm happy to help you. Please repeat your question."
        }
        return fallbacks.get(language, fallbacks["en"])
    
    def _get_conversation(self, session_id: str) -> List[Dict]:
        """Get conversation history for session"""
        if not session_id:
            return []
        
        return self.conversations.get(session_id, [])
    
    def _update_conversation(self, session_id: str, user_input: str, response: str, language: str):
        """Update conversation history"""
        if not session_id:
            return
        
        if session_id not in self.conversations:
            self.conversations[session_id] = []
        
        # Add exchange to history
        exchange = {
            "user": user_input,
            "assistant": response,
            "language": language,
            "timestamp": datetime.now().isoformat()
        }
        
        self.conversations[session_id].append(exchange)
        
        # Keep only last 20 exchanges to prevent memory issues
        if len(self.conversations[session_id]) > 20:
            self.conversations[session_id] = self.conversations[session_id][-20:]
    
    async def check_ollama_health(self) -> bool:
        """Check if Ollama is running and accessible"""
        try:
            url = f"{self.ollama_host}/api/version"
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                async with session.get(url) as response:
                    return response.status == 200
                    
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False
    
    async def list_available_models(self) -> List[str]:
        """List available models in Ollama"""
        try:
            url = f"{self.ollama_host}/api/tags"
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        models = [model["name"] for model in data.get("models", [])]
                        return models
                    else:
                        return []
                        
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []
    
    async def ensure_models_available(self) -> Dict[str, bool]:
        """Ensure required models are available"""
        try:
            available_models = await self.list_available_models()
            
            results = {
                "default_model": self.default_model in available_models,
                "indic_model": self.indic_model in available_models
            }
            
            # Try to pull missing models
            if not results["default_model"]:
                logger.info(f"Pulling default model: {self.default_model}")
                await self._pull_model(self.default_model)
                results["default_model"] = True
            
            if not results["indic_model"] and self.indic_model != self.default_model:
                logger.info(f"Pulling Indic model: {self.indic_model}")
                await self._pull_model(self.indic_model)
                results["indic_model"] = True
            
            return results
            
        except Exception as e:
            logger.error(f"Model availability check failed: {e}")
            return {"default_model": False, "indic_model": False}
    
    async def _pull_model(self, model_name: str):
        """Pull a model from Ollama"""
        try:
            url = f"{self.ollama_host}/api/pull"
            payload = {"name": model_name}
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=300)) as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        logger.info(f"Successfully pulled model: {model_name}")
                    else:
                        logger.error(f"Failed to pull model {model_name}: {response.status}")
                        
        except Exception as e:
            logger.error(f"Model pull failed for {model_name}: {e}")
    
    def get_service_info(self) -> Dict:
        """Get service information"""
        return {
            "ollama_host": self.ollama_host,
            "default_model": self.default_model,
            "indic_model": self.indic_model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "active_conversations": len(self.conversations),
            "supported_languages": list(self.system_prompts.keys())
        }
    
    def clear_conversation(self, session_id: str):
        """Clear conversation history for session"""
        if session_id in self.conversations:
            del self.conversations[session_id]
            logger.info(f"Cleared conversation for session: {session_id}")