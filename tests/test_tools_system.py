"""Tests for system tools."""

import json

import pytest

from mcpserve_py.tools.system import get_datetime


class TestGetDatetime:
    def test_utc_default(self) -> None:
        result = json.loads(get_datetime())
        assert result["timezone"] == "UTC"
        assert "datetime" in result
        assert "date" in result
        assert "time" in result
        assert "unix_timestamp" in result

    def test_specific_timezone(self) -> None:
        result = json.loads(get_datetime("America/New_York"))
        assert result["timezone"] == "America/New_York"
        assert "datetime" in result

    def test_another_timezone(self) -> None:
        result = json.loads(get_datetime("Asia/Tokyo"))
        assert result["timezone"] == "Asia/Tokyo"

    def test_invalid_timezone(self) -> None:
        with pytest.raises(ValueError, match="Unknown timezone"):
            get_datetime("Invalid/Timezone")

    def test_result_format(self) -> None:
        result = json.loads(get_datetime())
        # date should be YYYY-MM-DD
        parts = result["date"].split("-")
        assert len(parts) == 3
        assert len(parts[0]) == 4  # year
        # time should be HH:MM:SS
        parts = result["time"].split(":")
        assert len(parts) == 3
