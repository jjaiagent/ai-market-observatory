import json
import re
from openai import OpenAI
from backend.config import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)

VALID_SIGNALS = {"BUY", "SELL", "HOLD"}


def parse_ai_response(raw: str) -> dict:
    """
    Extract JSON from AI response. Returns fallback HOLD/0 on parse failure.
    Handles JSON embedded anywhere in a text response.
    """
    # Try direct parse first
    try:
        data = json.loads(raw.strip())
        return _validate_response(data)
    except json.JSONDecodeError:
        pass

    # Try extracting JSON block from text
    match = re.search(r"\{[^{}]+\}", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            return _validate_response(data)
        except json.JSONDecodeError:
            pass

    return {"signal": "HOLD", "confidence": 0, "reasoning": "Parse failed", "key_risks": None}


def _validate_response(data: dict) -> dict:
    signal = str(data.get("signal", "HOLD")).upper()
    if signal not in VALID_SIGNALS:
        signal = "HOLD"
    confidence = max(0, min(100, int(data.get("confidence", 0))))
    reasoning = str(data.get("reasoning", ""))
    key_risks = data.get("key_risks", None)
    return {"signal": signal, "confidence": confidence, "reasoning": reasoning, "key_risks": key_risks}


def analyze_retail(ticker: str, run_date: str) -> dict:
    """
    Zero-context AI analysis (simulates retail investor asking ChatGPT).
    """
    prompt = (
        f"Today is {run_date}. Based on recent news, should I buy, sell, or hold {ticker}? "
        f"Return ONLY a JSON object with no extra text: "
        f'{{"signal": "BUY|SELL|HOLD", "confidence": 0-100, "reasoning": "one sentence"}}'
    )
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=150,
    )
    raw = response.choices[0].message.content or ""
    result = parse_ai_response(raw)
    result["raw_response"] = raw
    return result


def analyze_institutional(ticker: str, run_date: str, context: dict) -> dict:
    """
    Rich-context AI analysis (simulates institutional AI with macro + technical data).
    """
    headlines = context.get("headlines", ["No news"] * 3)
    prompt = (
        f"Analyze {ticker} as of {run_date}.\n\n"
        f"Context:\n"
        f"- 30-day price trend: {context.get('trend_30d', 0)}%\n"
        f"- RSI (14d): {context.get('rsi', 50)}\n"
        f"- Volume vs 30d average: {context.get('vol_ratio', 1.0)}x\n"
        f"- Sector ({context.get('sector', 'Unknown')}) 30d performance: {context.get('sector_perf', 0)}%\n"
        f"- Recent headlines:\n"
        f"  1. {headlines[0] if len(headlines) > 0 else 'None'}\n"
        f"  2. {headlines[1] if len(headlines) > 1 else 'None'}\n"
        f"  3. {headlines[2] if len(headlines) > 2 else 'None'}\n"
        f"- Macro environment: {context.get('macro', '')}\n\n"
        f"Return ONLY a JSON object with no extra text: "
        f'{{"signal": "BUY|SELL|HOLD", "confidence": 0-100, '
        f'"reasoning": "2-3 sentences", "key_risks": "1 sentence"}}'
    )
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=250,
    )
    raw = response.choices[0].message.content or ""
    result = parse_ai_response(raw)
    result["raw_response"] = raw
    return result
