"""Turns away requests another website caused, and requests for a host name this server does not use.

The API has no sign-in. Without this check any web page could post to it, and a domain
re-pointed at this machine (DNS rebinding) could read it through the browser.
"""

from __future__ import annotations

from ipaddress import ip_address
from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from paperseek_community.api_dependencies import error_payload

_READ_ONLY = frozenset({"GET", "HEAD", "OPTIONS"})


def host_name(authority: str) -> str:
    """The host of a Host header or URL authority: lower case, without port, brackets or a trailing dot."""
    try:
        # Neither header carries credentials, and "name@127.0.0.1" must not read as an address.
        return "" if "@" in authority else (urlsplit(f"//{authority}").hostname or "").rstrip(".")
    except ValueError:
        return ""


def configured_name(value: str) -> str:
    """A host from configuration as a Host header would carry it.

    It may have been pasted as an address with scheme and port, or be a bare IPv6 address or a non-ASCII domain.
    """
    value = value.rpartition("//")[2]
    try:
        return str(ip_address(value))
    except ValueError:
        name = host_name(value)
    try:
        return name.encode("idna").decode("ascii")
    except UnicodeError:
        return name


def _address_or_localhost(name: str) -> bool:
    """A re-pointed domain reaches the server under its own name, never under an IP address or localhost."""
    if name == "localhost":
        return True
    try:
        ip_address(name)
    except ValueError:
        return False
    return True


def _http_origin(value: str) -> tuple[str, str, int] | None:
    try:
        url = urlsplit(value)
        if (url.scheme not in {"http", "https"} or not url.hostname or url.username is not None
                or url.path or url.query or url.fragment):
            return None
        port = url.port if url.port is not None else (443 if url.scheme == "https" else 80)
        return url.scheme, url.hostname, port
    except ValueError:
        return None


class RequestGuard:
    """Answers to localhost, IP addresses and the listed host names. An explicit * accepts any name."""

    def __init__(self, app: ASGIApp, allowed_hosts: frozenset[str]) -> None:
        self.app = app
        self.allowed_hosts = None if "*" in allowed_hosts else frozenset(
            filter(None, map(configured_name, allowed_hosts)))

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            headers = Headers(scope=scope)
            host = headers.get("host", "")
            name = host_name(host)
            if self.allowed_hosts is not None and not (_address_or_localhost(name) or name in self.allowed_hosts):
                refusal = JSONResponse(status_code=421, content=error_payload(
                    "host_not_allowed",
                    f'This PaperSeek server does not answer to the host name "{name or host}". Add it to '
                    "PAPERSEEK_ALLOWED_HOSTS and restart. Behind a proxy, this is the Host header the proxy sends."))
                await refusal(scope, receive, send)
                return
            if scope["method"] not in _READ_ONLY and self._cross_site(headers, host, scope.get("scheme", "http")):
                refusal = JSONResponse(status_code=403, content=error_payload(
                    "cross_site_request",
                    "Open the workspace and API at the same scheme, host and port. Behind a reverse proxy, "
                    "preserve the public host, port and scheme."))
                await refusal(scope, receive, send)
                return
        await self.app(scope, receive, send)

    @staticmethod
    def _cross_site(headers: Headers, host: str, scheme: str) -> bool:
        site = headers.get("sec-fetch-site")
        if site is not None:
            # "none" is a request the user made directly, such as from the address bar.
            return site not in {"same-origin", "none"}
        origin = headers.get("origin")
        if origin is None:
            return False  # Not a browser: scripts, the command line and other local programs.
        # Without Fetch Metadata, compare the browser's origin with the public request origin.
        source = _http_origin(origin)
        return source is None or source != _http_origin(f"{scheme}://{host}")
