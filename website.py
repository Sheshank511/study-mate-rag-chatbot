"""Load readable text from explicitly supplied public HTTP(S) pages."""

import http.client
import ipaddress
import re
import socket
import ssl
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from langchain_core.documents import Document


MAX_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 4
MAX_URLS = 10


class WebsiteError(ValueError):
    pass


class PageParser(HTMLParser):
    SKIP = {"script", "style", "nav", "footer", "header", "aside", "noscript", "template", "svg", "head"}
    FOCUS = {"main", "article"}
    BLOCK = {"p", "div", "section", "main", "article", "li", "br", "hr", "pre", "blockquote", "tr", "td", "th",
             "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = []
        self.focus = []
        self.in_title = False
        self.title = []
        self.all_text = []
        self.focus_text = []

    def _append(self, text):
        self.all_text.append(text)
        if self.focus:
            self.focus_text.append(text)

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag in self.SKIP:
            self.skip.append(tag)
        if self.skip:
            return
        if tag in self.FOCUS:
            self.focus.append(tag)
        if tag in self.BLOCK:
            self._append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag in self.BLOCK:
            self._append("\n")
        if self.focus and tag == self.focus[-1]:
            self.focus.pop()

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        elif not self.skip:
            self._append(data)

    def extract(self):
        def clean(parts):
            return "\n".join(
                line for raw in "".join(parts).splitlines()
                if (line := re.sub(r"[^\S\n]+", " ", raw).strip())
            )

        return clean(self.focus_text) or clean(self.all_text), " ".join("".join(self.title).split())


def _public_addresses(host, port):
    """Resolve once, validate every address, and use only those resolved addresses."""
    try:
        addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise WebsiteError("The website hostname could not be resolved.") from exc
    ips = list(dict.fromkeys(address[4][0] for address in addresses))
    for value in ips:
        ip = ipaddress.ip_address(value)
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise WebsiteError("Only public internet addresses are supported.")
    if not ips:
        raise WebsiteError("No public address was found.")
    return ips


def _request(url):
    if any(char.isspace() or ord(char) < 32 for char in url):
        raise WebsiteError("Enter a valid HTTP or HTTPS URL.")
    try:
        parsed = urlsplit(url)
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        host = parsed.hostname
    except ValueError as exc:
        raise WebsiteError("Enter a valid HTTP or HTTPS URL.") from exc
    if (parsed.scheme not in {"http", "https"} or not host or
            parsed.username is not None or parsed.password is not None):
        raise WebsiteError("Enter a public HTTP or HTTPS URL without credentials.")
    if port != (443 if parsed.scheme == "https" else 80):
        raise WebsiteError("Use the website's standard HTTP or HTTPS port.")
    ips = _public_addresses(host, port)

    def connect_resolved(_address, timeout, source_address):
        # Pin the validated IPs while HTTP/TLS keeps the original hostname.
        for ip in ips:
            try:
                return socket.create_connection((ip, port), timeout, source_address)
            except OSError as exc:
                last_error = exc
        raise last_error

    if parsed.scheme == "https":
        connection = http.client.HTTPSConnection(host, port, timeout=15, context=ssl.create_default_context())
    else:
        connection = http.client.HTTPConnection(host, port, timeout=15)
    connection._create_connection = connect_resolved
    target = parsed.path or "/"
    if parsed.query:
        target += "?" + parsed.query
    try:
        connection.request("GET", target, headers={
            "User-Agent": "StudyMate/1.0",
            "Accept": "text/html,application/xhtml+xml,text/plain",
            "Accept-Encoding": "identity",
        })
        with connection.getresponse() as response:
            if response.status in {301, 302, 303, 307, 308}:
                location = response.getheader("Location")
                if not location:
                    raise WebsiteError("The website returned an invalid redirect.")
                return urljoin(url, location), None, None
            if response.status != 200:
                raise WebsiteError(f"The website returned HTTP {response.status}.")
            content_type = response.headers.get_content_type()
            if content_type not in {"text/html", "application/xhtml+xml", "text/plain"}:
                raise WebsiteError("The URL must point to an HTML or plain-text documentation page.")
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise WebsiteError("The website returned an unsupported compressed response.")
            content = response.read(MAX_BYTES + 1)
            if len(content) > MAX_BYTES:
                raise WebsiteError("The page exceeds the 2 MB download limit.")
            charset = response.headers.get_content_charset() or "utf-8"
            try:
                text = content.decode(charset, errors="replace")
            except LookupError:
                text = content.decode("utf-8", errors="replace")
            return None, text, content_type
    except (OSError, http.client.HTTPException, UnicodeError, ValueError) as exc:
        if isinstance(exc, WebsiteError):
            raise
        raise WebsiteError("Unable to download the website. Check the URL and try again.") from exc
    finally:
        connection.close()


def load_website(url):
    current = url.strip()
    for _ in range(MAX_REDIRECTS + 1):
        redirect, content, content_type = _request(current)
        if redirect:
            current = redirect
            continue
        if content_type == "text/plain":
            text, title = content.strip(), ""
        else:
            parser = PageParser()
            parser.feed(content)
            parser.close()
            text, title = parser.extract()
        if not text:
            raise WebsiteError("No readable text was found. Try a static documentation page.")
        return Document(page_content=text, metadata={
            "source": current, "title": title or current, "source_type": "website"
        })
    raise WebsiteError("The website returned too many redirects.")


def load_websites(urls):
    unique_urls = list(dict.fromkeys(url.strip() for url in urls if url.strip()))
    if not unique_urls or len(unique_urls) > MAX_URLS:
        raise WebsiteError(f"Provide between 1 and {MAX_URLS} page URLs.")
    documents = []
    for url in unique_urls:
        try:
            documents.append(load_website(url))
        except WebsiteError as exc:
            raise WebsiteError(f"{url}: {exc}") from exc
    return documents
