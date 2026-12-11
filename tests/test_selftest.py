"""The original self-test script must keep passing (``python3 selftest.py``)."""
import selftest


def test_selftest_passes(capsys):
    assert selftest.run() == 0
    assert "FAIL" not in capsys.readouterr().out
