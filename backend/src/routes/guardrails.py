"""Guardrails API routes for managing LLM safety settings."""

from fastapi import APIRouter, Depends

from src.config import get_config
from src.dependencies import require_assistant
from src.guardrails import GuardrailsConfig
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/guardrails", tags=["guardrails"])


@router.get("")
async def get_guardrails_status():
    """Get current guardrails configuration and status.
    
    Returns:
        Current guardrails settings and enabled guards.
    """
    config = get_config()
    
    return {
        "enabled": config.guardrails.enabled,
        "input_guards": {
            "prompt_injection": config.guardrails.block_prompt_injection,
            "pii_detection": config.guardrails.detect_pii_input,
            "toxicity_filter": config.guardrails.block_toxic_input,
        },
        "output_guards": {
            "hallucination_check": config.guardrails.check_hallucination,
            "pii_redaction": config.guardrails.redact_pii_output,
            "toxicity_filter": config.guardrails.block_toxic_output,
        },
        "thresholds": {
            "toxicity": config.guardrails.toxicity_threshold,
            "prompt_injection": config.guardrails.prompt_injection_threshold,
        },
    }


@router.post("/test")
async def test_guardrails(
    text: str,
    guard_type: str = "all",
    assistant = Depends(require_assistant),
):
    """Test guardrails on a given text without processing.
    
    Args:
        text: Text to test through guardrails.
        guard_type: Type of guard to test - "input", "output", or "all".
        
    Returns:
        Guardrails validation results.
    """
    results = {}
    
    if guard_type in ("input", "all"):
        input_result = assistant.guardrails.validate_input(text)
        results["input"] = input_result.to_dict()
    
    if guard_type in ("output", "all"):
        output_result = assistant.guardrails.validate_output(text, [])
        results["output"] = output_result.to_dict()
    
    logger.info(
        "Guardrails test completed",
        text_length=len(text),
        guard_type=guard_type,
        results=results,
    )
    
    return {
        "text_tested": text[:100] + "..." if len(text) > 100 else text,
        "results": results,
    }
