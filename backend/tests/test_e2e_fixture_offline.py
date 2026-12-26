"""The browser tests' backend must not reach live sources (verify.ps1 promises synthetic data only; owner, 26/12/2026: a bank's page asked VNDirect)."""

import importlib.util
import socket
from pathlib import Path

import pytest

FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "e2e" / "fixture_backend.py"


def test_the_browser_tests_backend_refuses_every_address_but_its_own_machine(monkeypatch):
    spec = importlib.util.spec_from_file_location("e2e_fixture_backend", FIXTURE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, *a, **k: [("resolved", host)])
    module.stay_offline()
    with pytest.raises(socket.gaierror, match="api-finfo.vndirect.com.vn"):
        socket.getaddrinfo("api-finfo.vndirect.com.vn", 443)
    assert socket.getaddrinfo("127.0.0.1", 8765) == [("resolved", "127.0.0.1")]
