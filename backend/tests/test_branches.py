from unittest.mock import Mock

import pytest

from app.branches import TEST, check_endpoints, verify_branch


@pytest.mark.parametrize("suffix", ["", "?sslmode=require", "-pooler.neon.tech/db"])
def test_reject_same_endpoint(suffix):
    dev = "postgresql+psycopg://ep-dev.neon.tech/db"
    test = dev + suffix if not suffix.startswith("-") else "postgresql+psycopg://ep-dev" + suffix
    with pytest.raises(RuntimeError):
        check_endpoints(dev, test)


@pytest.mark.parametrize("actual", [None, "production", "development", "transcription-error"])
def test_wrong_branch_stops_before_writes(actual):
    connection = Mock()
    connection.scalar.return_value = actual
    with pytest.raises(RuntimeError):
        verify_branch(connection, TEST)
    connection.execute.assert_not_called()
