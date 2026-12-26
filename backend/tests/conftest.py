"""Every request of a TestClient opens an event loop, and with it a socket pair, about 2.100 in the API tests, so now and then an
unrelated test met the one socket Windows refuses when its temporary ports start over. The tests use the app's own retry, unlogged."""

from investment_agent import net_retry

net_retry.install()
