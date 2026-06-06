"""Tests for dispute_ai and ai_client modules."""
import pytest


class TestAskAI:
    @pytest.mark.anyio
    async def test_no_api_key_returns_empty(self):
        from app.services.ai_client import ask_ai
        result = await ask_ai("test prompt")
        assert result == ""


class TestAssessDispute:
    @pytest.mark.anyio
    async def test_assess_dispute_no_ai(self):
        from app.services.dispute_ai import assess_dispute
        result = await assess_dispute("体检", 500.0)
        assert result == ""
