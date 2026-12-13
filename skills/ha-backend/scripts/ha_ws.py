#!/usr/bin/env python3
"""Minimal Home Assistant websocket client, standard library only.

Runs inside the Advanced SSH & Web Terminal add-on, where SUPERVISOR_TOKEN is set and the Supervisor proxies Core's
websocket at ws://supervisor/core/websocket. From a laptop, pipe it over SSH without copying it:

    ssh <ha-ssh> python3 - '{"type":"get_config"}' < ha_ws.py
    ssh <ha-ssh> python3 - '{"type":"config/entity_registry/list"}' '{"type":"config/label_registry/list"}' < ha_ws.py

Each argument is one JSON message; the "id" is added for you. Each result prints as one JSON line, in order.
Exit code 1 if any call failed.

Elsewhere, set HA_WS_URL and HA_TOKEN instead, for example inside Core (command_line scripts), where Core's own
SUPERVISOR_TOKEN is refused by the Supervisor's websocket proxy:

    HA_WS_URL=ws://localhost:8123/api/websocket HA_TOKEN=<long-lived token> python3 ha_ws.py '{"type":"get_states"}'

Read the long-lived token from secrets.yaml at run time; never print it, never commit it.

Also importable: `with HAWebSocket() as ha: ha.call("get_states")`.
"""
import base64
import json
import os
import socket
import ssl
import struct
import sys
from urllib.parse import urlparse

DEFAULT_URL = "ws://supervisor/core/websocket"


class HAError(RuntimeError):
    pass


class HAWebSocket:
    def __init__(self, url=None, token=None, timeout=30):
        self.url = url or os.environ.get("HA_WS_URL") or DEFAULT_URL
        self.token = token or os.environ.get("HA_TOKEN") or os.environ.get("SUPERVISOR_TOKEN")
        if not self.token:
            raise HAError("no token: set SUPERVISOR_TOKEN (SSH add-on) or HA_TOKEN")
        self.timeout = timeout
        self.sock = None
        self.buf = b""
        self.next_id = 1

    # -- connection ---------------------------------------------------------------------------------------------
    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *exc):
        self.close()

    def connect(self):
        u = urlparse(self.url)
        secure = u.scheme == "wss"
        port = u.port or (443 if secure else 80)
        sock = socket.create_connection((u.hostname, port), timeout=self.timeout)
        if secure:
            sock = ssl.create_default_context().wrap_socket(sock, server_hostname=u.hostname)
        self.sock = sock
        key = base64.b64encode(os.urandom(16)).decode()
        host = u.hostname if u.port is None else f"{u.hostname}:{u.port}"
        self.sock.sendall(
            (
                f"GET {u.path or '/'} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            ).encode()
        )
        while b"\r\n\r\n" not in self.buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise HAError("connection closed during handshake")
            self.buf += chunk
        head, self.buf = self.buf.split(b"\r\n\r\n", 1)
        status = head.split(b"\r\n", 1)[0].decode(errors="replace")
        if " 101 " not in status + " ":
            raise HAError(f"websocket upgrade refused: {status}")

        hello = self.recv()
        if hello.get("type") != "auth_required":
            raise HAError(f"unexpected greeting: {hello}")
        self.send({"type": "auth", "access_token": self.token})
        res = self.recv()
        if res.get("type") != "auth_ok":
            # Never echo the token; HA's message says only that it was invalid.
            raise HAError(f"auth failed: {res.get('message', res.get('type'))}")
        self.ha_version = res.get("ha_version")

    def close(self):
        if self.sock:
            try:
                self._send_frame(0x8, b"")
            except OSError:
                pass
            self.sock.close()
            self.sock = None

    # -- frames -------------------------------------------------------------------------------------------------
    def _send_frame(self, opcode, payload):
        mask = os.urandom(4)
        n = len(payload)
        if n < 126:
            head = bytes([0x80 | opcode, 0x80 | n])
        elif n < 65536:
            head = bytes([0x80 | opcode, 0x80 | 126]) + struct.pack(">H", n)
        else:
            head = bytes([0x80 | opcode, 0x80 | 127]) + struct.pack(">Q", n)
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _need(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise HAError("connection closed")
            self.buf += chunk

    def _read_frame(self):
        self._need(2)
        fin = self.buf[0] & 0x80
        opcode = self.buf[0] & 0x0F
        masked = self.buf[1] & 0x80
        n = self.buf[1] & 0x7F
        off = 2
        if n == 126:
            self._need(4)
            n = struct.unpack(">H", self.buf[2:4])[0]
            off = 4
        elif n == 127:
            self._need(10)
            n = struct.unpack(">Q", self.buf[2:10])[0]
            off = 10
        if masked:  # servers don't mask, but tolerate it
            self._need(off + 4)
            mask = self.buf[off : off + 4]
            off += 4
        self._need(off + n)
        payload = self.buf[off : off + n]
        self.buf = self.buf[off + n :]
        if masked:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        return fin, opcode, payload

    def send(self, obj):
        self._send_frame(0x1, json.dumps(obj).encode())

    def recv(self):
        """The next JSON message. Joins fragmented frames, answers pings, raises on close."""
        parts = []
        while True:
            fin, opcode, payload = self._read_frame()
            if opcode == 0x9:  # ping
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:  # pong
                continue
            if opcode == 0x8:
                raise HAError("server closed the connection")
            parts.append(payload)
            if fin:
                return json.loads(b"".join(parts))

    # -- calls --------------------------------------------------------------------------------------------------
    def call(self, type_, **fields):
        """Send one command and return its `result`. Skips event messages for other subscriptions."""
        msg_id = self.next_id
        self.next_id += 1
        self.send({"id": msg_id, "type": type_, **fields})
        while True:
            msg = self.recv()
            if msg.get("id") != msg_id or msg.get("type") != "result":
                continue
            if not msg.get("success"):
                err = msg.get("error") or {}
                raise HAError(f"{type_}: {err.get('code')}: {err.get('message')}")
            return msg.get("result")


def main(argv):
    if not argv:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    failed = False
    with HAWebSocket() as ha:
        for raw in argv:
            msg = json.loads(raw)
            msg.pop("id", None)
            type_ = msg.pop("type")
            try:
                print(json.dumps({"type": type_, "result": ha.call(type_, **msg)}))
            except HAError as e:
                failed = True
                print(json.dumps({"type": type_, "error": str(e)}))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
