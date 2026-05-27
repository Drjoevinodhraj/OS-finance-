from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

from src.llm.models import ModelProvider, get_model

router = APIRouter(prefix="/api")

class FinLLMRequest(BaseModel):
    query: str
    model_name: Optional[str] = "gpt-4.1"
    model_provider: Optional[str] = "OpenAI"

@router.post("/finllm/chat")
async def finllm_chat(request: FinLLMRequest):
    try:
        api_key = os.getenv(f"{request.model_provider.upper()}_API_KEY")
        if not api_key:
            try:
                provider_enum = ModelProvider(request.model_provider)
            except ValueError:
                return {"response": "No API key configured. Please add your API key in Settings."}

        system_prompt = """You are a financial analyst AI assistant. Provide clear, data-driven answers about:
- Company financials, valuation, and fundamentals
- Market trends and economic indicators
- Investment strategies and portfolio management
- Risk assessment and analysis
- Financial modeling and forecasting

Be concise but thorough. Support claims with reasoning. When uncertain, say so."""
        try:
            provider_enum = ModelProvider(request.model_provider)
        except ValueError:
            provider_enum = ModelProvider.OPENAI

        model = get_model(
            model_provider=provider_enum,
            model_name=request.model_name,
            api_key=api_key if api_key else None,
        )

        response = model.invoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": request.query},
        ])

        return {"response": response.content}

    except Exception as e:
        error_msg = str(e)
        if "API key" in error_msg.lower() or "auth" in error_msg.lower() or "401" in error_msg:
            return {"response": "API key error. Please check your API keys in Settings."}
        return {"response": f"I encountered an error processing your request. Please try again or check your model configuration."}
