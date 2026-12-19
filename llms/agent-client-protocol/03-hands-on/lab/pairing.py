"""One temporary phone listener, one invitation, one approved browser tab."""
import asyncio
import base64
import datetime as dt
import io
import ipaddress
from pathlib import Path
import re
import secrets
import socket
import ssl
import tempfile
import time

from aiohttp import web
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
import psutil
import segno

PRIVATE = [ipaddress.ip_network(cidr) for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def addresses():
    return {item.address: name for name, items in psutil.net_if_addrs().items()
            for item in items if item.family == socket.AF_INET
            and any(ipaddress.ip_address(item.address) in net for net in PRIVATE)}


def tls_for(ip):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, ip)])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(minutes=5))
            .not_valid_after(now + dt.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip))]), False)
            .sign(key, hashes.SHA256()))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "identity.pem"
        path.write_bytes(cert.public_bytes(serialization.Encoding.PEM) + key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()))
        context.load_cert_chain(path)
    return context, cert.fingerprint(hashes.SHA256()).hex(":").upper()


def matches(value, expected):
    return bool(expected and isinstance(value, str) and value.isascii()
                and secrets.compare_digest(value, expected))


class Pairing:
    invite_seconds = 120
    session_seconds = 3600

    def __init__(self, factory):
        self.factory = factory
        self.lock = asyncio.Lock()
        self.runner = self.timer = None
        self.sockets = set()
        self.clear()

    def clear(self):
        self.phase = "off"
        self.ticket = self.code = self.secret = self.attempt = None
        self.deadline = 0

    def schedule(self, seconds):
        if self.timer:
            self.timer.cancel()
        self.deadline = time.monotonic() + seconds
        self.timer = asyncio.get_running_loop().call_later(
            seconds, lambda: asyncio.create_task(self.expire()))

    async def expire(self):
        async with self.lock:
            if time.monotonic() >= self.deadline:
                await self.stop()

    def active(self, phase):
        return self.phase == phase and time.monotonic() < self.deadline

    def valid(self, token):
        return self.active("connected") and matches(token, self.secret)

    async def stop(self):
        self.clear()
        if self.timer:
            self.timer.cancel()
        for ws in tuple(self.sockets):
            await ws.close(code=1008)
        if self.runner:
            await self.runner.cleanup()
            self.runner = None

    async def start(self, address):
        if self.runner:
            raise web.HTTPConflict(text="Disconnect the current phone first.")
        if address in addresses():
            bind, self.host = address, address + ":8766"
            tls, self.fingerprint = tls_for(address)
        elif re.fullmatch(r"[a-z0-9-]+\.[a-z0-9.-]+\.ts\.net", address):
            # Only the user's Tailscale Serve proxy can forward to this local listener.
            bind, self.host = "127.0.0.1", address
            tls, self.fingerprint = None, ""
        else:
            raise web.HTTPBadRequest(text="Choose a private address or your Tailscale hostname.")
        self.ticket = secrets.token_urlsafe(32)
        self.phase = "invited"
        self.runner = web.AppRunner(self.factory(self), shutdown_timeout=1)
        try:
            await self.runner.setup()
            await web.TCPSite(self.runner, bind, 8766, ssl_context=tls).start()
        except OSError as exc:
            await self.stop()
            raise web.HTTPConflict(text="Port 8766 unavailable. Check the network and try again.") from exc
        self.schedule(self.invite_seconds)

    def info(self):
        result = dict(phase=self.phase, seconds=max(0, int(self.deadline-time.monotonic())))
        if self.phase == "off":
            result["addresses"] = addresses()
        elif self.phase == "invited":
            url = "https://" + self.host + "/#pair=" + self.ticket
            buf = io.BytesIO()
            segno.make_qr(url).save(buf, kind="png", scale=7, border=4)
            result.update(qr=base64.b64encode(buf.getvalue()).decode(), host=self.host,
                          fingerprint=self.fingerprint, url=url)
        elif self.phase == "pending":
            result.update(code=self.code, attempt=self.attempt)
        return result

    async def control(self, request):
        async with self.lock:
            action = request.match_info["op"]
            if action == "start":
                await self.start((await request.json()).get("address", ""))
            elif action == "approve":
                body = await request.json()
                if not self.active("pending") or not matches(body.get("attempt"), self.attempt):
                    raise web.HTTPConflict(text="Invitation expired. Start again.")
                self.phase = "connected"
                self.schedule(self.session_seconds)
            elif action == "stop":
                await self.stop()
            return web.json_response(self.info(), headers={"Cache-Control": "no-store"})

    async def redeem(self, request):
        if request.headers.get("Origin") != "https://" + self.host:
            raise web.HTTPForbidden()
        body = await request.json()
        if self.active("invited") and matches(body.get("ticket"), self.ticket):
            self.ticket = None
            self.phase = "pending"
            self.code = f"{secrets.randbelow(1000000):06d}"
            self.attempt = secrets.token_urlsafe(16)
            self.secret = secrets.token_urlsafe(32)
            return web.json_response({"code": self.code, "secret": self.secret},
                                     headers={"Cache-Control": "no-store"})
        if matches(body.get("secret"), self.secret) and self.active(self.phase):
            return web.json_response({"approved": self.phase == "connected"})
        raise web.HTTPForbidden()
