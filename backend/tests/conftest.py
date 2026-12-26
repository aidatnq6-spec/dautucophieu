"""Windows on this machine refuses one socket each time its temporary ports run past 65535 and start again at 49152 (WinError 10055, 15 of 15
wraps measured on 26/12/2026; the next try always worked). Every request of a TestClient opens an event loop, and with it a socket pair,
about 2.100 in the API tests, so now and then an unrelated test failed. That pair is asked for once more on that error alone."""

import socket

WSAENOBUFS = 10055


def retry_once(pair):
    def socketpair_retrying(*args, **kwargs):
        try:
            return pair(*args, **kwargs)
        except OSError as exc:
            if getattr(exc, "winerror", None) != WSAENOBUFS:
                raise
            return pair(*args, **kwargs)
    return socketpair_retrying


socket.socketpair = retry_once(socket.socketpair)
