import pytest
import json
from unittest.mock import MagicMock
from backend.ai_analyzer import parse_ai_response, analyze_retail, analyze_institutional


def test_parse_valid_json():
    raw = '{"signal": "BUY", "confidence": 75, "reasoning": "Strong momentum", "key_risks": "Valuation"}'
    result = parse_ai_response(raw)
    assert result["signal"] == "BUY"
    assert result["confidence"] == 75
    assert result["reasoning"] == "Strong momentum"


def test_parse_json_embedded_in_text():
    raw = 'Here is my analysis: {"signal": "HOLD", "confidence": 50, "reasoning": "Mixed signals"}'
    result = parse_ai_response(raw)
    assert result["signal"] == "HOLD"


def test_parse_invalid_returns_hold_fallback():
    result = parse_ai_response("Sorry, I cannot provide financial advice.")
    assert result["signal"] == "HOLD"
    assert result["confidence"] == 0


def test_analyze_retail_calls_openai(mocker):
    mock_response = MagicMock()
    mock_response.choices[0].message.content = '{"signal": "BUY", "confidence": 80, "reasoning": "Positive news"}'
    mocker.patch("backend.ai_analyzer.client.chat.completions.create", return_value=mock_response)

    result = analyze_retail("AAPL", "2026-02-28")
    assert result["signal"] in ("BUY", "SELL", "HOLD")
    assert 0 <= result["confidence"] <= 100


def test_analyze_institutional_includes_context(mocker):
    mock_response = MagicMock()
    mock_response.choices[0].message.content = json.dumps({
        "signal": "SELL", "confidence": 65,
        "reasoning": "Overbought conditions", "key_risks": "Fed policy"
    })
    mock_create = mocker.patch(
        "backend.ai_analyzer.client.chat.completions.create",
        return_value=mock_response
    )

    context = {
        "trend_30d": 15.2, "rsi": 72.1, "vol_ratio": 1.3,
        "sector": "Technology", "sector_perf": 8.5,
        "headlines": ["Headline 1", "Headline 2", "Headline 3"],
        "macro": "10-year Treasury: 4.25%. VIX: 18.5 (moderate)."
    }
    result = analyze_institutional("AAPL", "2026-02-28", context)

    call_args = mock_create.call_args
    prompt_content = call_args[1]["messages"][0]["content"]
    assert "RSI" in prompt_content
    assert "AAPL" in prompt_content
    assert result["signal"] in ("BUY", "SELL", "HOLD")
