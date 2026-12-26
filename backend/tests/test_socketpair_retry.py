"""The retry in conftest.py answers one Windows failure only, once."""

import socket

import pytest

import conftest


def failing(code, times):
    left = [times]

    def pair(*args, **kwargs):
        if left[0]:
            left[0] -= 1
            error = OSError(code, "socket")
            error.winerror = code
            raise error
        return "pair"
    return pair


def test_the_failure_at_the_end_of_the_port_range_is_tried_once_more():
    assert conftest.retry_once(failing(10055, 1))() == "pair"
    with pytest.raises(OSError):
        conftest.retry_once(failing(10055, 2))()


def test_any_other_failure_still_fails():
    with pytest.raises(OSError):
        conftest.retry_once(failing(10048, 1))()


def test_the_event_loops_of_the_tests_use_it():
    assert socket.socketpair.__name__ == "socketpair_retrying"
