import pytest

from jane.body.scheduler import BodyScheduler


def test_fractional_cadence():
    scheduler = BodyScheduler()
    assert sum(scheduler.due(i / 30) for i in range(300)) == 120
    assert scheduler.skipped == 180


def test_stall_and_invalid_timestamps():
    scheduler = BodyScheduler()
    assert scheduler.due(1)
    assert scheduler.due(10)
    for timestamp in (10, 9, float("nan"), float("inf"), 10.001):
        assert not scheduler.due(timestamp)
    assert scheduler.due(10.09)


@pytest.mark.parametrize("rate", [4, 31, float("nan")])
def test_invalid_rate(rate):
    with pytest.raises(ValueError):
        BodyScheduler(rate)
