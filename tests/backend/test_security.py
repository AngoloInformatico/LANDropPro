from pathlib import Path
import pytest
from app.core.security import UnsafePathError, confined_path, safe_relative_path

@pytest.mark.parametrize("value", ["../secret.txt", "..\\secret.txt", "/tmp/file", "C:/secret.txt", "a/../../b"])
def test_rejects_path_traversal(value):
    with pytest.raises(UnsafePathError): safe_relative_path(value)

def test_confined_path_preserves_unicode_and_nested_structure(tmp_path: Path):
    assert confined_path(tmp_path, "foto/estate è.png") == (tmp_path / "foto" / "estate è.png").resolve()

