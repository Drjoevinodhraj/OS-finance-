from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

_MODELS_LOADED = False
_finchat_tokenizer = None
_finchat_model = None
_finsent_tokenizer = None
_finsent_model = None


def _load_finchat() -> None:
    global _finchat_tokenizer, _finchat_model, _MODELS_LOADED
    if _finchat_model is not None:
        return
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import torch
        logger.info("Loading FinChat-XS (360M financial chat model)...")
        _finchat_tokenizer = AutoTokenizer.from_pretrained("oopere/FinChat-XS")
        _finchat_model = AutoModelForCausalLM.from_pretrained(
            "oopere/FinChat-XS", torch_dtype=torch.float16, device_map="auto"
        )
        _MODELS_LOADED = True
        logger.info("FinChat-XS loaded successfully")
    except Exception as e:
        logger.warning(f"Failed to load FinChat-XS: {e}")


def _load_finsent() -> None:
    global _finsent_tokenizer, _finsent_model, _MODELS_LOADED
    if _finsent_model is not None:
        return
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import torch
        logger.info("Loading Llama-FinSent-S (pruned sentiment model)...")
        _finsent_tokenizer = AutoTokenizer.from_pretrained("oopere/Llama-FinSent-S")
        _finsent_model = AutoModelForCausalLM.from_pretrained(
            "oopere/Llama-FinSent-S", torch_dtype=torch.float16, device_map="auto"
        )
        _MODELS_LOADED = True
        logger.info("Llama-FinSent-S loaded successfully")
    except Exception as e:
        logger.warning(f"Failed to load Llama-FinSent-S: {e}")


def finchat_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    _load_finchat()
    if _finchat_model is None:
        return {"status": "error", "error": "FinChat-XS model not available"}
    import torch
    question = input_data.get("query", input_data.get("question", ""))
    messages = [{"role": "user", "content": question}]
    prompt = _finchat_tokenizer.apply_chat_template(messages, tokenize=False)
    inputs = _finchat_tokenizer(prompt, return_tensors="pt").to(_finchat_model.device)
    outputs = _finchat_model.generate(
        **inputs, max_new_tokens=256, temperature=0.7, top_p=0.9,
        do_sample=True, repetition_penalty=1.2,
    )
    response = _finchat_tokenizer.decode(
        outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True
    )
    return {
        "status": "ok",
        "model": "FinChat-XS",
        "query": question,
        "response": response.strip(),
        "parameters": "360M",
    }


def finsent_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    _load_finsent()
    if _finsent_model is None:
        return {"status": "error", "error": "Llama-FinSent-S model not available"}
    import torch
    text = input_data.get("text", input_data.get("query", ""))
    prompt = f"Analyze the sentiment of this financial text: {text}\nSentiment:"
    inputs = _finsent_tokenizer(prompt, return_tensors="pt").to(_finsent_model.device)
    outputs = _finsent_model.generate(
        **inputs, max_new_tokens=32, temperature=0.3, do_sample=False,
    )
    result = _finsent_tokenizer.decode(
        outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True
    ).strip()
    sentiment = "neutral"
    if any(w in result.lower() for w in ["positive", "bullish", "optimistic"]):
        sentiment = "positive"
    elif any(w in result.lower() for w in ["negative", "bearish", "pessimistic"]):
        sentiment = "negative"
    return {
        "status": "ok",
        "model": "Llama-FinSent-S",
        "text": text,
        "sentiment": sentiment,
        "raw_output": result,
        "parameters": "~740M (26% pruned from 1B)",
    }


def finllm_analyze_workflow(input_data: dict[str, Any]) -> dict[str, Any]:
    query = input_data.get("query", "")
    texts = input_data.get("texts", [query] if query else [])
    results = {}
    if texts:
        results["sentiment"] = finsent_agent({"text": texts[0]})
    if query:
        results["chat"] = finchat_agent({"query": query})
    return {
        "status": "ok",
        "models_loaded": _MODELS_LOADED,
        "query": query,
        "results": results,
        "combined": results.get("chat", {}).get("response", ""),
    }


FINLLM_AGENTS = {
    "finchat": finchat_agent,
    "finsent": finsent_agent,
    "finllm-analysis": finllm_analyze_workflow,
}
