import pytest

from jevbench.settings import Settings


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        openrouter_api_key="test-key",
        jev_backend="openrouter",
        data_dir=tmp_path / "data",
        runs_dir=tmp_path / "runs",
        results_dir=tmp_path / "results",
        cache_dir=tmp_path / "cache",
    )
