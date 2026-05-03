"""Unit tests for trusted-hosts middleware."""

from __future__ import annotations

import json

import pytest

from lauren_middlewares import trusted_hosts

from ..conftest import build_request, passthrough


class TestTrustedHostsConfiguration:
    def test_requires_at_least_one_host(self):
        with pytest.raises(ValueError, match="at least one"):
            trusted_hosts(allowed_hosts=[])


class TestTrustedHostsExactMatch:
    async def test_exact_match_allowed(self):
        mw = trusted_hosts(allowed_hosts=["example.com"])()
        request = build_request("GET", "/x", {"host": "example.com"})
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200

    async def test_with_port_stripped(self):
        mw = trusted_hosts(allowed_hosts=["example.com"])()
        request = build_request("GET", "/x", {"host": "example.com:8080"})
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200

    async def test_unmatched_host_returns_400(self):
        mw = trusted_hosts(allowed_hosts=["example.com"])()
        request = build_request("GET", "/x", {"host": "evil.com"})
        response = await mw.dispatch(request, passthrough)
        assert response.status == 400
        body = json.loads(response.body)
        assert body["error"]["code"] == "untrusted_host"

    async def test_missing_host_returns_400(self):
        mw = trusted_hosts(allowed_hosts=["example.com"])()
        request = build_request("GET", "/x")
        response = await mw.dispatch(request, passthrough)
        assert response.status == 400
        body = json.loads(response.body)
        assert body["error"]["code"] == "missing_host_header"

    async def test_case_insensitive(self):
        mw = trusted_hosts(allowed_hosts=["EXAMPLE.com"])()
        request = build_request("GET", "/x", {"host": "Example.COM"})
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200


class TestTrustedHostsWildcard:
    async def test_subdomain_wildcard(self):
        mw = trusted_hosts(allowed_hosts=["*.example.com"])()
        for host in ("api.example.com", "deep.api.example.com"):
            request = build_request("GET", "/x", {"host": host})
            response = await mw.dispatch(request, passthrough)
            assert response.status == 200, f"{host} should match"

    async def test_subdomain_wildcard_does_not_match_apex(self):
        # *.example.com does NOT match example.com (matches NestJS / Starlette).
        mw = trusted_hosts(allowed_hosts=["*.example.com"])()
        request = build_request("GET", "/x", {"host": "example.com"})
        response = await mw.dispatch(request, passthrough)
        assert response.status == 400

    async def test_apex_can_be_added_alongside_wildcard(self):
        mw = trusted_hosts(allowed_hosts=["example.com", "*.example.com"])()
        for host in ("example.com", "api.example.com"):
            request = build_request("GET", "/x", {"host": host})
            response = await mw.dispatch(request, passthrough)
            assert response.status == 200

    async def test_full_wildcard_matches_anything(self):
        mw = trusted_hosts(allowed_hosts=["*"])()
        for host in ("example.com", "anything.tld", "192.0.2.1"):
            request = build_request("GET", "/x", {"host": host})
            response = await mw.dispatch(request, passthrough)
            assert response.status == 200


class TestTrustedHostsIPv6:
    async def test_ipv6_host_supported(self):
        mw = trusted_hosts(allowed_hosts=["[::1]"])()
        request = build_request("GET", "/x", {"host": "[::1]:8080"})
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200
