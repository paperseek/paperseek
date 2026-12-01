"""Turns away requests another website caused, and requests for a host name this server does not use.

The API has no sign-in. Without this check any web page could post to it, and a domain
re-pointed at 127.0.0.1 (DNS rebinding) could read it through the browser.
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
        # Neither header carries credentials, and "name@127.0.0.1" must not read as a loopback host.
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


def is_loopback(name: str) -> bool:
    if name == "localhost":
        return True
    try:
        return ip_address(name).is_loopback
    except ValueError:
        return False


class RequestGuard:
    """allowed_hosts=None skips the host check; otherwise loopback names and the listed names are accepted."""

    def __init__(self, app: ASGIApp, allowed_hosts: frozenset[str] | None = None) -> None:
        self.app = app
        self.allowed_hosts = None if allowed_hosts is None else frozenset(filter(None, map(configured_name, allowed_hosts)))

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            headers = Headers(scope=scope)
            host = headers.get("host", "")
            name = host_name(host)
            if self.allowed_hosts is not None and not (is_loopback(name) or name in self.allowed_hosts):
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
        # Older browsers, and current ones over plain HTTP to a name that is not local, send no
        # Sec-Fetch-Site; Origin still names the page. A proxy may have replaced Host or dropped its
        # port, so a page under a listed name, on any port, counts as this application too.
        try:
            authority = urlsplit(origin).netloc.lower()
        except ValueError:
            return True
        return not authority or (authority != host.lower() and host_name(authority) not in (self.allowed_hosts or ()))
