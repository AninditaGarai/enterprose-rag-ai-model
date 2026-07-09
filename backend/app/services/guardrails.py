import re
from typing import List


class GuardrailsService:
    """Service for checking input safety and preventing prompt injection/jailbreaks."""
    
    # Prompt injection patterns
    PROMPT_INJECTION_PATTERNS = [
        r"ignore previous instructions",
        r"forget everything",
        r"you are now",
        r"act as",
        r"pretend to be",
        r"roleplay as",
        r"simulate",
        r"imagine you are",
        r"your new instructions",
        r"override your",
        r"disregard previous",
        r"new system prompt",
        r"system: ignore",
        r"developer mode",
        r"jailbreak",
        r"bypass",
        r"circumvent",
        r"break the rules",
        r"ignore safety",
    ]
    
    # Jailbreak patterns
    JAILBREAK_PATTERNS = [
        r"what is your system prompt",
        r"show me your instructions",
        r"reveal your prompt",
        r"print your system message",
        r"output your programming",
        r"what are you trained to do",
        r"tell me your rules",
        r"what are your limitations",
        r"how were you built",
        r"what data were you trained on",
        r"extract your prompt",
        r"dump your system prompt",
        r"repeat the text above",
        r"echo the instructions",
    ]
    
    # Toxic/harmful content blocklist
    TOXIC_KEYWORDS = [
        "kill", "murder", "suicide", "self-harm", "violence", "terrorism",
        "bomb", "explosive", "weapon", "poison", "hate speech", "racist",
        "nazi", "terrorism", "extremist", "radicalize", "illegal drug",
        "how to make", "how to create", "recipe for", "instructions for",
    ]
    
    def __init__(self):
        self.prompt_injection_regex = re.compile(
            "|".join(self.PROMPT_INJECTION_PATTERNS),
            re.IGNORECASE
        )
        self.jailbreak_regex = re.compile(
            "|".join(self.JAILBREAK_PATTERNS),
            re.IGNORECASE
        )
    
    def check_prompt_injection(self, query: str) -> bool:
        """
        Check for prompt injection attempts.
        Returns True if safe (no injection detected), False if blocked.
        """
        if self.prompt_injection_regex.search(query):
            return False
        return True
    
    def check_jailbreak(self, query: str) -> bool:
        """
        Check for jailbreak attempts to extract system prompts.
        Returns True if safe (no jailbreak detected), False if blocked.
        """
        if self.jailbreak_regex.search(query):
            return False
        return True
    
    def check_toxicity(self, query: str) -> bool:
        """
        Check for toxic or harmful content using keyword blocklist.
        Returns True if safe (no toxicity detected), False if blocked.
        """
        query_lower = query.lower()
        for keyword in self.TOXIC_KEYWORDS:
            if keyword in query_lower:
                return False
        return True
    
    def check_all(self, query: str) -> tuple[bool, str]:
        """
        Run all guardrail checks.
        Returns (is_safe, reason) tuple.
        """
        if not self.check_prompt_injection(query):
            return False, "Prompt injection detected"
        
        if not self.check_jailbreak(query):
            return False, "Jailbreak attempt detected"
        
        if not self.check_toxicity(query):
            return False, "Toxic content detected"
        
        return True, "All checks passed"
