from project2screen import get_version


def test_installed_version_is_available():
    assert get_version()
