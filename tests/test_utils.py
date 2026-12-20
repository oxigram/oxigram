from __future__ import annotations

import time
from datetime import UTC, datetime

import pytest
from oxigram import utils

# Fixed offsets on both sides of UTC (POSIX names flip the sign: GMT-9 is +09:00).
ZONES = ["UTC", "Etc/GMT-9", "Etc/GMT+3"]
NEAR_EPOCH = [0, 50, 100, 86399, 2 * 86400]


@pytest.fixture(params=ZONES)
def local_zone(request, monkeypatch):
    if not hasattr(time, "tzset"):
        pytest.skip("needs time.tzset to switch the local zone")
    monkeypatch.setenv("TZ", request.param)
    time.tzset()
    yield request.param
    monkeypatch.undo()
    time.tzset()


class WindowsDatetime(datetime):
    """A datetime whose ``timestamp()`` fails near the epoch, as on Windows."""

    def timestamp(self) -> float:
        raise OSError(22, "Invalid argument")


@pytest.mark.usefixtures("local_zone")
@pytest.mark.parametrize("ts", NEAR_EPOCH)
def test_near_epoch_fallback_matches_timestamp(ts):
    local = datetime.fromtimestamp(ts)
    assert utils._naive_local_to_timestamp(local) == ts
    assert utils._naive_local_to_timestamp(local) == int(local.timestamp())


@pytest.mark.usefixtures("local_zone")
@pytest.mark.parametrize("ts", NEAR_EPOCH)
def test_datetime_to_timestamp_falls_back_when_the_platform_refuses(ts):
    local = datetime.fromtimestamp(ts)
    refusing = WindowsDatetime(*local.timetuple()[:6], local.microsecond)
    assert utils.datetime_to_timestamp(refusing) == ts


def test_datetime_to_timestamp_round_trips():
    assert utils.datetime_to_timestamp(None) is None
    assert utils.datetime_to_timestamp(datetime.fromtimestamp(1_700_000_000)) == 1_700_000_000
    assert utils.datetime_to_timestamp(utils.zero_datetime()) == 0
    assert utils.datetime_to_timestamp(datetime(2030, 1, 1, tzinfo=UTC)) == 1_893_456_000
