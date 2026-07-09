import redis
import json
from typing import List, Dict, Optional
from ..config import settings


class MemoryService:
    def __init__(self):
        self.redis_client = redis.from_url(settings.REDIS_URL)
    
    def add_message(self, session_id: str, role: str, content: str):
        """Add a message to the conversation memory."""
        key = f"conversation:{session_id}"
        
        # Get existing messages
        existing = self.get_conversation(session_id)
        
        # Add new message
        existing.append({"role": role, "content": content})
        
        # Keep only last N turns
        if len(existing) > settings.MAX_CONVERSATION_TURNS * 2:  # *2 for user + assistant
            existing = existing[-settings.MAX_CONVERSATION_TURNS * 2:]
        
        # Store in Redis
        self.redis_client.set(key, json.dumps(existing))
    
    def get_conversation(self, session_id: str) -> List[Dict]:
        """Get conversation history for a session."""
        key = f"conversation:{session_id}"
        data = self.redis_client.get(key)
        
        if data:
            return json.loads(data)
        return []
    
    def clear_conversation(self, session_id: str):
        """Clear conversation history for a session."""
        key = f"conversation:{session_id}"
        self.redis_client.delete(key)
    
    def get_messages_for_llm(self, session_id: str) -> List[Dict]:
        """Get conversation history formatted for LLM."""
        messages = self.get_conversation(session_id)
        return messages
