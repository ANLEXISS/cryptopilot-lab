import pytest
from cryptopilot.config import Settings
from pydantic import ValidationError


def test_live_trading_cannot_be_enabled() -> None:
    with pytest.raises(ValidationError, match="intentionally unavailable"):
        Settings(live_trading=True)
