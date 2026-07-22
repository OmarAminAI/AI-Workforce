import pytest

from src.core.config import Settings


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "http://localhost:3000, https://example.com",
            ["http://localhost:3000", "https://example.com"],
        ),
        (
            '["http://localhost:3000", "https://example.com"]',
            ["http://localhost:3000", "https://example.com"],
        ),
    ],
)
def test_cors_origins_support_both_environment_forms(raw: str, expected: list[str]) -> None:
    settings = Settings(_env_file=None, CORS_ORIGINS=raw)
    assert settings.cors_origins == expected


def test_cors_json_must_be_a_list() -> None:
    with pytest.raises(ValueError):
        Settings(_env_file=None, CORS_ORIGINS='{"origin": "http://localhost"}')
