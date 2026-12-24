from pathlib import Path

import pytest


@pytest.fixture
def aws_config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An AWS config file whose default profile is in us-east-2 and whose `custom` profile is in us-west-1."""
    path = tmp_path / "config"
    path.write_text("[default]\nregion = us-east-2\n\n[profile custom]\nregion = us-west-1\n")
    monkeypatch.setenv("AWS_CONFIG_FILE", str(path))
