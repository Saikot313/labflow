import pytest

from app.estimator import estimate_wait, smoothed


def test_single_sample_is_returned_as_is():
    assert smoothed([90.0]) == 90.0


def test_recent_samples_weigh_more():
    assert smoothed([60.0, 60.0, 120.0]) == pytest.approx(78.0)


def test_too_few_samples_gives_no_estimate():
    avg, wait = estimate_wait([60.0, 60.0], waiting=3)
    assert avg == 60.0
    assert wait is None


def test_estimate_adds_remaining_time_of_current_token():
    _, wait = estimate_wait([60.0, 60.0, 60.0], waiting=4, called_elapsed=20.0)
    assert wait == pytest.approx(280.0)


def test_overdue_current_token_adds_nothing():
    _, wait = estimate_wait([60.0, 60.0, 60.0], waiting=4, called_elapsed=100.0)
    assert wait == pytest.approx(240.0)