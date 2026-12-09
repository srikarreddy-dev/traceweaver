"""Bounded, loopback-only development OTLP/HTTP trace receiver."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import BinaryIO

from .otlp import decode_payload

MAX_BYTES = 2 * 1024 * 1024


class Receiver(HTTPServer):
    def __init__(self, address: tuple[str, int], output: BinaryIO):
        if address[0] != "127.0.0.1":
            raise ValueError("receiver is loopback-only")
        self.output = output
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(10)
        super().setup()

    def log_message(self, format, *args):
        # Never log request headers, paths, bodies or payload-derived exceptions.
        pass

    def respond(self, status: int, body: bytes = b"{}", media="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/v1/traces":
            self.respond(404)
            return
        media = self.headers.get_content_type()
        if media not in {"application/json", "application/x-protobuf"}:
            self.respond(415)
            return
        if self.headers.get("Content-Encoding", "identity").lower() != "identity":
            self.respond(415)
            return
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(lengths) != 1:
            self.respond(411)
            return
        length = lengths[0]
        if not length.isascii() or not length.isdigit() or len(length) > 10:
            self.respond(400)
            return
        length = int(length)
        if length > MAX_BYTES:
            self.respond(413)
            return
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                self.respond(400)
                return
            spans = decode_payload(body, media)
            encoded = "".join(json.dumps(asdict(span), allow_nan=False) + "\n"
                              for span in spans).encode("utf-8")
        except ImportError:
            self.respond(415)
            return
        except (ValueError, TypeError, OverflowError, RecursionError):
            self.respond(400)
            return
        except TimeoutError:
            self.respond(408)
            return
        except Exception as error:
            # Protobuf DecodeError is optional: recognize it only on this path.
            if type(error).__name__ == "DecodeError":
                self.respond(400)
                return
            raise
        try:
            self.server.output.write(encoded)
            self.server.output.flush()
        except OSError:
            self.respond(503)
            return
        self.respond(200, b"" if media == "application/x-protobuf" else b"{}", media)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="traceweaver-receive")
    parser.add_argument("--output", required=True, type=Path,
                        help="New JSONL file; existing files will not be overwritten")
    parser.add_argument("--port", type=int, default=4318)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("port must be 1..65535")
    try:
        import os
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as output, Receiver(("127.0.0.1", args.port), output) as server:
            print(f"Listening on http://127.0.0.1:{args.port}/v1/traces", flush=True)
            print("Local development only. Span names and allowlisted attributes may be sensitive.",
                  flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except OSError as error:
        print(f"traceweaver-receive: {error}", file=sys.stderr)
        return 2
    return 0
