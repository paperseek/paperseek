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


class RequestGuard:
    """Answers to localhost, IP addresses and the listed host names; allowed_hosts=None or "*" answers to any name."""

    def __init__(self, app: ASGIApp, allowed_hosts: frozenset[str] | None = None) -> None:
        self.app = app
        self.allowed_hosts = None if allowed_hosts is None or "*" in allowed_hosts else frozenset(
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
            if scope["method"] not in _READ_ONLY and self._cross_site(headers, host):
                refusal = JSONResponse(status_code=403, content=error_payload(
                    "cross_site_request",
                    "Requests from another website are refused. If this is PaperSeek's own page behind a proxy, "
                    "add the host name in the address bar to PAPERSEEK_ALLOWED_HOSTS and restart."))
                await refusal(scope, receive, send)
                return
        await self.app(scope, receive, send)

    def _cross_site(self, headers: Headers, host: str) -> bool:
        site = headers.get("sec-fetch-site")
        if site is not None:
            # "none" is a request the user made directly, such as from the address bar.
            return site not in {"same-origin", "none"}
        origin = headers.get("origin")
        if origin is None:
            return False  # Not a browser: scripts, the command line and other local programs.
        # Only older browsers, and current ones over plain HTTP to a name that is not local, get here:
        # they send no Sec-Fetch-Site, and Origin still names the page. A proxy may have replaced Host
        # or dropped its port, so in this case a page under a listed name counts as this application.
        try:
            authority = urlsplit(origin).netloc.lower()
        except ValueError:
            return True
        return not authority or (authority != host.lower() and host_name(authority) not in (self.allowed_hosts or ()))
