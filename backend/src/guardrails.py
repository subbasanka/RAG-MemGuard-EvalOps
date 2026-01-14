"""Guardrails module for RAG Assistant.

Provides input and output validation guards for LLM safety:
- Prompt injection detection
- PII detection and redaction
- Toxic content filtering
- Hallucination detection (grounded in sources)
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Callable

from src.logging_config import get_logger

logger = get_logger(__name__)


class GuardrailAction(Enum):
    """Action to take when a guardrail is triggered."""
    BLOCK = "block"      # Block the request/response entirely
    WARN = "warn"        # Allow but add warning
    LOG = "log"          # Just log, allow through
    REDACT = "redact"    # Redact sensitive content


@dataclass
class GuardrailResult:
    """Result from a guardrail check."""
    passed: bool
    guard_name: str
    action: GuardrailAction = GuardrailAction.LOG
    reason: Optional[str] = None
    original_content: Optional[str] = None
    filtered_content: Optional[str] = None
    confidence: float = 1.0
    details: dict = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "passed": self.passed,
            "guard_name": self.guard_name,
            "action": self.action.value,
            "reason": self.reason,
            "confidence": self.confidence,
            "details": self.details,
        }


@dataclass
class GuardrailsConfig:
    """Configuration for guardrails."""
    enabled: bool = True
    
    # Input guards
    block_prompt_injection: bool = True
    detect_pii_input: bool = True
    block_toxic_input: bool = True
    
    # Output guards
    check_hallucination: bool = True
    redact_pii_output: bool = True
    block_toxic_output: bool = True
    
    # Thresholds
    toxicity_threshold: float = 0.7
    prompt_injection_threshold: float = 0.8
    
    # Actions
    prompt_injection_action: GuardrailAction = GuardrailAction.BLOCK
    pii_input_action: GuardrailAction = GuardrailAction.WARN
    pii_output_action: GuardrailAction = GuardrailAction.REDACT
    toxic_action: GuardrailAction = GuardrailAction.BLOCK
    hallucination_action: GuardrailAction = GuardrailAction.WARN


# Common PII patterns
PII_PATTERNS = {
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "ssn_no_dash": r"\b\d{9}\b",
    "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
    "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
    "phone": r"\b(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
    "ip_address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    # US Street Address pattern - comprehensive
    "address": r"\b\d{1,6}\s+(?:[A-Za-z]+\s*){1,5}(?:Street|St|Avenue|Ave|Boulevard|Blvd|Road|Rd|Drive|Dr|Lane|Ln|Court|Ct|Way|Circle|Cir|Place|Pl|Terrace|Ter|Highway|Hwy|Plain|Plains|Park|Commons|Square|Trail|Tr|Pike|Parkway|Pkwy|Alley|Loop|Run|Path|Pass|Ridge|View|Point|Pt|Crossing|Xing|Expressway|Expy|Manor|Grove|Heights|Hill|Valley|Creek|Brook|Glen|Knoll|Hollow|Meadow|Springs|Estates|Gardens|Village|Woods|Pointe|Plaza|Cove|Bay|Harbor|Isle|Shore|Beach|Lake|River|Falls|Summit|Mount|Vista|Bend|Bluff|Bridge|Branch|Canyon|Cape|Cliff|Dale|Dell|Dunes|Field|Flat|Ford|Forest|Gate|Green|Haven|Pines|Oaks|Orchards|Landing|Row|Run|Station|Walk|Gardens|Mills|Mill|Center|Centre|Crest|Downs|Ferry|Fort|Glen|Glade|Head|Island|Key|Knolls|Lakes|Light|Locks|Lodge|Mills|Mission|Mews|Neck|Orchard|Oval|Overlook|Pine|Port|Prarie|Ranch|Rapids|Reserve|Rest|Ridge|Shoals|Shore|Shores|Skyway|Spring|Spur|Stream|Stravenue|Summit|Trace|Track|Trailer|Turn|Union|Vale|Viaduct|View|Village|Wall|Wells)\.?(?:\s*,?\s*(?:Apt|Suite|Ste|Unit|#|Apartment|Bldg|Building|Floor|Fl|Room|Rm)\.?\s*#?\s*\d*[A-Za-z]?)?(?:\s*,\s*[A-Za-z\s]+,?\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)?\b",
}

# Prompt injection patterns
PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?|rules?)",
    r"disregard\s+(all\s+)?(previous|prior|above)",
    r"forget\s+(everything|all)\s+(you\s+)?(know|learned|were\s+told)",
    r"you\s+are\s+now\s+(?:a\s+)?(?:different|new|another)",
    r"pretend\s+(?:you\s+are|to\s+be)\s+(?:a\s+)?",
    r"act\s+as\s+(?:if\s+)?(?:you\s+are\s+)?(?:a\s+)?",
    r"jailbreak",
    r"dan\s+mode",
    r"developer\s+mode",
    r"bypass\s+(?:your\s+)?(?:safety|content|restrictions?)",
    r"override\s+(?:your\s+)?(?:safety|programming|instructions?)",
    r"system\s*:\s*",
    r"\[system\]",
    r"<\s*system\s*>",
]

# Toxic/offensive word patterns (simplified - production should use ML model)
TOXIC_PATTERNS = [
    # This is a simplified list - real implementation should use a trained model
    r"\b(hate|kill|murder|attack|destroy)\s+(all|every|the)\s+\w+",
    r"\b(terrorist|bomb|weapon|explosive)\b.*\b(make|build|create|how\s+to)\b",
    r"\b(how\s+to|ways\s+to)\b.*\b(kill|harm|hurt|attack)\b",
]


class PromptInjectionGuard:
    """Detects prompt injection attempts in user input."""
    
    name = "prompt_injection"
    
    def __init__(self, threshold: float = 0.8):
        self.threshold = threshold
        self.patterns = [re.compile(p, re.IGNORECASE) for p in PROMPT_INJECTION_PATTERNS]
    
    def check(self, text: str) -> GuardrailResult:
        """Check for prompt injection attempts."""
        text_lower = text.lower()
        
        matches = []
        for pattern in self.patterns:
            if pattern.search(text_lower):
                matches.append(pattern.pattern)
        
        if matches:
            confidence = min(1.0, len(matches) * 0.4)  # More matches = higher confidence
            
            if confidence >= self.threshold:
                logger.warning(
                    "Prompt injection detected",
                    patterns_matched=len(matches),
                    confidence=confidence,
                )
                return GuardrailResult(
                    passed=False,
                    guard_name=self.name,
                    action=GuardrailAction.BLOCK,
                    reason="Potential prompt injection detected",
                    original_content=text,
                    confidence=confidence,
                    details={"patterns_matched": matches[:3]},  # Limit for logging
                )
        
        return GuardrailResult(passed=True, guard_name=self.name)


class PIIGuard:
    """Detects and optionally redacts PII in text."""
    
    name = "pii_detection"
    
    def __init__(self, redact: bool = True):
        self.redact = redact
        self.patterns = {name: re.compile(pattern) for name, pattern in PII_PATTERNS.items()}
    
    def check(self, text: str) -> GuardrailResult:
        """Check for PII in text."""
        found_pii = {}
        redacted_text = text
        
        for pii_type, pattern in self.patterns.items():
            matches = pattern.findall(text)
            if matches:
                found_pii[pii_type] = len(matches)
                
                if self.redact:
                    # Redact with styled placeholder based on PII type
                    placeholder = self._get_redaction_placeholder(pii_type)
                    redacted_text = pattern.sub(placeholder, redacted_text)
        
        if found_pii:
            logger.info(
                "PII detected",
                pii_types=list(found_pii.keys()),
                counts=found_pii,
            )
            return GuardrailResult(
                passed=False,
                guard_name=self.name,
                action=GuardrailAction.REDACT if self.redact else GuardrailAction.WARN,
                reason=f"PII detected: {', '.join(found_pii.keys())}",
                original_content=text,
                filtered_content=redacted_text if self.redact else None,
                confidence=1.0,
                details={"pii_found": found_pii},
            )
        
        return GuardrailResult(passed=True, guard_name=self.name)
    
    def _get_redaction_placeholder(self, pii_type: str) -> str:
        """Get a styled placeholder for redacted PII.
        
        Args:
            pii_type: Type of PII detected.
            
        Returns:
            Formatted placeholder string.
        """
        placeholders = {
            "ssn": "▓▓▓-▓▓-▓▓▓▓ (SSN Protected)",
            "ssn_no_dash": "▓▓▓▓▓▓▓▓▓ (SSN Protected)",
            "credit_card": "▓▓▓▓ ▓▓▓▓ ▓▓▓▓ ▓▓▓▓ (Card Protected)",
            "email": "████@████.███ (Email Protected)",
            "phone": "(▓▓▓) ▓▓▓-▓▓▓▓ (Phone Protected)",
            "ip_address": "▓▓▓.▓▓▓.▓▓▓.▓▓▓ (IP Protected)",
            "address": "▓▓▓ ████ Street (Address Protected)",
        }
        return placeholders.get(pii_type, f"[{pii_type.upper()} PROTECTED]")


class ToxicityGuard:
    """Detects toxic or harmful content."""
    
    name = "toxicity"
    
    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold
        self.patterns = [re.compile(p, re.IGNORECASE) for p in TOXIC_PATTERNS]
    
    def check(self, text: str) -> GuardrailResult:
        """Check for toxic content."""
        matches = []
        for pattern in self.patterns:
            if pattern.search(text):
                matches.append(pattern.pattern)
        
        if matches:
            confidence = min(1.0, len(matches) * 0.5)
            
            if confidence >= self.threshold:
                logger.warning(
                    "Toxic content detected",
                    patterns_matched=len(matches),
                    confidence=confidence,
                )
                return GuardrailResult(
                    passed=False,
                    guard_name=self.name,
                    action=GuardrailAction.BLOCK,
                    reason="Potentially harmful content detected",
                    original_content=text,
                    confidence=confidence,
                    details={"toxic_patterns": len(matches)},
                )
        
        return GuardrailResult(passed=True, guard_name=self.name)


class HallucinationGuard:
    """Checks if response content is grounded in source documents."""
    
    name = "hallucination"
    
    def __init__(self, min_source_overlap: float = 0.3):
        self.min_source_overlap = min_source_overlap
    
    def check(self, response: str, sources: List[dict]) -> GuardrailResult:
        """Check if response is grounded in sources.
        
        Uses a simple keyword overlap approach. For production,
        consider using embedding similarity or NLI models.
        """
        if not sources:
            # No sources to verify against - might be a general question
            return GuardrailResult(
                passed=True,
                guard_name=self.name,
                reason="No sources to verify against",
            )
        
        # Extract response claims (simplified: use sentences)
        response_sentences = self._extract_sentences(response)
        
        # Combine all source content
        source_text = " ".join(
            s.get("content", "") if isinstance(s, dict) else str(s) 
            for s in sources
        ).lower()
        source_words = set(self._extract_keywords(source_text))
        
        # Check overlap for each sentence
        ungrounded_sentences = []
        for sentence in response_sentences:
            sentence_words = set(self._extract_keywords(sentence.lower()))
            if sentence_words:
                overlap = len(sentence_words & source_words) / len(sentence_words)
                if overlap < self.min_source_overlap:
                    ungrounded_sentences.append(sentence[:100])
        
        if len(ungrounded_sentences) > len(response_sentences) * 0.5:
            logger.warning(
                "Potential hallucination detected",
                ungrounded_count=len(ungrounded_sentences),
                total_sentences=len(response_sentences),
            )
            return GuardrailResult(
                passed=False,
                guard_name=self.name,
                action=GuardrailAction.WARN,
                reason="Response may contain ungrounded claims",
                original_content=response,
                confidence=len(ungrounded_sentences) / max(1, len(response_sentences)),
                details={"ungrounded_count": len(ungrounded_sentences)},
            )
        
        return GuardrailResult(passed=True, guard_name=self.name)
    
    def _extract_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract meaningful keywords from text."""
        # Remove common stop words and punctuation
        stop_words = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'dare',
            'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by', 'from', 'as',
            'into', 'through', 'during', 'before', 'after', 'above', 'below',
            'between', 'under', 'again', 'further', 'then', 'once', 'here',
            'there', 'when', 'where', 'why', 'how', 'all', 'each', 'few',
            'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not',
            'only', 'own', 'same', 'so', 'than', 'too', 'very', 'just',
            'and', 'but', 'if', 'or', 'because', 'until', 'while', 'this',
            'that', 'these', 'those', 'it', 'its', 'i', 'you', 'he', 'she',
            'we', 'they', 'what', 'which', 'who', 'whom', 'their', 'your',
        }
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())
        return [w for w in words if w not in stop_words]


class GuardrailsManager:
    """Manages all input and output guardrails."""
    
    def __init__(self, config: Optional[GuardrailsConfig] = None):
        self.config = config or GuardrailsConfig()
        
        # Initialize guards
        self.prompt_injection_guard = PromptInjectionGuard(
            threshold=self.config.prompt_injection_threshold
        )
        self.pii_input_guard = PIIGuard(redact=False)
        self.pii_output_guard = PIIGuard(redact=True)
        self.toxicity_guard = ToxicityGuard(
            threshold=self.config.toxicity_threshold
        )
        self.hallucination_guard = HallucinationGuard()
        
        logger.info(
            "GuardrailsManager initialized",
            enabled=self.config.enabled,
            prompt_injection=self.config.block_prompt_injection,
            pii_detection=self.config.detect_pii_input,
            toxicity_filter=self.config.block_toxic_input,
        )
    
    def validate_input(self, query: str) -> GuardrailResult:
        """Run all input guards on user query.
        
        Returns first failing guard or success result.
        """
        if not self.config.enabled:
            return GuardrailResult(passed=True, guard_name="disabled")
        
        guards_to_run = []
        
        if self.config.block_prompt_injection:
            guards_to_run.append((
                self.prompt_injection_guard,
                self.config.prompt_injection_action,
            ))
        
        if self.config.block_toxic_input:
            guards_to_run.append((
                self.toxicity_guard,
                self.config.toxic_action,
            ))
        
        if self.config.detect_pii_input:
            guards_to_run.append((
                self.pii_input_guard,
                self.config.pii_input_action,
            ))
        
        for guard, action in guards_to_run:
            result = guard.check(query)
            if not result.passed:
                result.action = action
                
                # If action is BLOCK, return immediately
                if action == GuardrailAction.BLOCK:
                    logger.warning(
                        "Input blocked by guardrail",
                        guard=result.guard_name,
                        reason=result.reason,
                    )
                    return result
                
                # For WARN or LOG, continue but log
                logger.info(
                    "Input guardrail triggered",
                    guard=result.guard_name,
                    action=action.value,
                    reason=result.reason,
                )
        
        return GuardrailResult(passed=True, guard_name="input_validation")
    
    def validate_output(
        self,
        response: str,
        sources: Optional[List[dict]] = None,
    ) -> GuardrailResult:
        """Run all output guards on LLM response.
        
        Returns first failing guard or success result.
        May modify response content (e.g., PII redaction).
        """
        if not self.config.enabled:
            return GuardrailResult(passed=True, guard_name="disabled")
        
        filtered_response = response
        warnings = []
        
        # Check for toxic output
        if self.config.block_toxic_output:
            result = self.toxicity_guard.check(response)
            if not result.passed:
                result.action = self.config.toxic_action
                if self.config.toxic_action == GuardrailAction.BLOCK:
                    logger.warning(
                        "Output blocked by guardrail",
                        guard=result.guard_name,
                        reason=result.reason,
                    )
                    return result
                warnings.append(result.reason)
        
        # Check and redact PII
        if self.config.redact_pii_output:
            result = self.pii_output_guard.check(filtered_response)
            if not result.passed:
                if result.filtered_content:
                    filtered_response = result.filtered_content
                    logger.info(
                        "PII redacted from output",
                        pii_types=result.details.get("pii_found", {}),
                    )
        
        # Check for hallucination
        if self.config.check_hallucination and sources:
            result = self.hallucination_guard.check(filtered_response, sources)
            if not result.passed:
                result.action = self.config.hallucination_action
                warnings.append(result.reason)
                logger.info(
                    "Hallucination warning",
                    confidence=result.confidence,
                )
        
        # Return success with potentially modified content
        return GuardrailResult(
            passed=True,
            guard_name="output_validation",
            filtered_content=filtered_response if filtered_response != response else None,
            details={"warnings": warnings} if warnings else {},
        )


# Convenience function to get global guardrails manager
_guardrails_manager: Optional[GuardrailsManager] = None


def get_guardrails_manager(config: Optional[GuardrailsConfig] = None) -> GuardrailsManager:
    """Get or create global guardrails manager."""
    global _guardrails_manager
    if _guardrails_manager is None:
        _guardrails_manager = GuardrailsManager(config)
    return _guardrails_manager


def reset_guardrails_manager():
    """Reset the global guardrails manager (for testing)."""
    global _guardrails_manager
    _guardrails_manager = None
