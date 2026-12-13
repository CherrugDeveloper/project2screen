"""Tests for the _validate_display_field internal function."""

import pytest

from project2screen.cast import _validate_display_field


class TestValidateDisplayField:
    """Tests for _validate_display_field validation logic."""

    def test_valid_field_passes(self):
        """Test that valid field passes validation."""
        display = {"uuid": {"data": "sink-123"}}
        # Should not raise any exception
        _validate_display_field(display, "uuid", str)

    def test_missing_field_raises_keyerror(self):
        """Test that missing field raises KeyError."""
        display = {}
        with pytest.raises(KeyError) as exc_info:
            _validate_display_field(display, "uuid", str)
        assert exc_info.value.args[0] == "uuid"

    def test_field_not_dict_raises_typeerror(self):
        """Test that field which is not a dict raises TypeError (line 85)."""
        display = {"uuid": "not-a-dict"}
        with pytest.raises(TypeError) as exc_info:
            _validate_display_field(display, "uuid", str)
        assert "missing data field" in str(exc_info.value)

    def test_field_dict_missing_data_key_raises_typeerror(self):
        """Test that dict without 'data' key raises TypeError (line 85)."""
        display = {"uuid": {"other_key": "value"}}
        with pytest.raises(TypeError) as exc_info:
            _validate_display_field(display, "uuid", str)
        assert "missing data field" in str(exc_info.value)

    def test_field_data_wrong_type_raises_typeerror(self):
        """Test that field data with wrong type raises TypeError (line 87)."""
        display = {"uuid": {"data": 42}}  # uuid should be str, not int
        with pytest.raises(TypeError) as exc_info:
            _validate_display_field(display, "uuid", str)
        assert "type error" in str(exc_info.value)
        assert "expected str" in str(exc_info.value)
