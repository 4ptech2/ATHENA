# KRONOS offline: the same tiny server, for computers with Python instead of Node.js.
import functools, http.server, io, os, re, secrets, socketserver, sys, threading, time, webbrowser, zipfile
from pathlib import Path

PORT = 5181
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app"))

class Handler(http.server.SimpleHTTPRequestHandler):
    # Keep a connection open for the next request, as Node.js and Windows' own server do. With HTTP/1.0 every one of
    # the page's 60 or so files takes a new connection, and on Windows a burst of them now and then fails
    # (net::ERR_NO_BUFFER_SPACE): Python then can't start in the page until it is reloaded (D148).
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True   # send each piece at once: otherwise a small answer on an open connection waits 40 ms
    timeout = 60                     # a connection that asks for nothing for a minute is closed, and its thread ends
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.js': 'text/javascript', '.mjs': 'text/javascript', '.wasm': 'application/wasm',
                      '.woff2': 'font/woff2', '.woff': 'font/woff', '.svg': 'image/svg+xml'}
    def log_message(self, *args):
        pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store' if self.server.drive else 'no-cache')
        super().end_headers()

    def send_head(self):
        if not self.server.drive:
            return super().send_head()
        if self.headers.get_all("Host") != [f"localhost:{PORT}"]:
            return self.send_error(403)
        # No listing, redirects or links into the private store, including Windows junctions.
        path = Path(self.translate_path(self.path))
        try:
            root = Path(self.directory).absolute()
            if path == root:
                path = root / "index.html"
            current = root
            for part in path.relative_to(root).parts:
                current /= part
                archive.kind(current)
            if archive.kind(path) != "file" or not path.resolve().is_relative_to(root.resolve()):
                return self.send_error(404)
            if path == root / "index.html":
                marker = b'<meta name="kronos-drive" content="">'
                page = path.read_bytes()
                if page.count(marker) != 1:
                    return self.send_error(503)
                data = page.replace(marker, marker.replace(b'""', b'"' + self.server.token.encode() + b'"'))
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("X-Frame-Options", "DENY")
                self.end_headers()
                return io.BytesIO(data)
        except (ValueError, OSError):
            return self.send_error(404)
        return super().send_head()

    def refuse_post(self, status, length):
        # Windows may reset a socket closed with unread bytes and lose the refusal.
        # Bound both the bytes discarded and the total wait, even for a trickling client.
        if length > 1024 * 1024:
            return self.send_error(413)
        deadline = time.monotonic() + 1
        previous = self.connection.gettimeout()
        try:
            while length:
                left = deadline - time.monotonic()
                if left <= 0:
                    break
                self.connection.settimeout(left)
                chunk = self.rfile.read1(min(length, 65536))
                if not chunk:
                    break
                length -= len(chunk)
        except OSError:
            pass  # Best effort if the client stops sending.
        finally:
            self.connection.settimeout(previous)
        self.send_error(status)

    def do_POST(self):
        self.close_connection = True
        lengths = self.headers.get_all("Content-Length", [])
        if "Transfer-Encoding" in self.headers or len(lengths) != 1 or not re.fullmatch("[0-9]{1,9}", lengths[0]):
            return self.send_error(400)
        length = int(lengths[0])
        if not self.server.drive or self.path != "/api/history":
            return self.refuse_post(404, length)
        host = f"localhost:{PORT}"
        expected = {"Host": host, "Origin": "http://" + host, "Content-Type": "application/octet-stream",
                    "X-Kronos-Save": self.server.token}
        if self.client_address[0] != "127.0.0.1" or any(self.headers.get_all(k) != [v] for k, v in expected.items()):
            return self.refuse_post(403, length)
        if not 0 < length <= archive.MAX_BODY:
            return self.send_error(413)
        if not self.server.saving.acquire(timeout=10):
            return self.refuse_post(503, length)
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                return self.send_error(400)
            archive.save(self.server.drive, body)
        except (ValueError, TypeError, RecursionError, OverflowError, zipfile.BadZipFile):
            return self.send_error(400)
        except OSError:
            return self.send_error(503)
        finally:
            self.server.saving.release()
        self.send_response(201)
        self.send_header("Content-Length", "0")
        self.end_headers()


def configure(server, drive):
    server.drive = None
    if drive:
        global archive
        sys.path.insert(0, str(Path(ROOT) / "toolchain" / "compiler"))
        import kronos_archive as archive
        work = archive.work_folder(drive).resolve()
        app = Path(ROOT).resolve()
        if work.is_relative_to(app) or app.is_relative_to(work):
            raise ValueError("Keep the app separate from work")
        server.drive = drive
        server.token = secrets.token_hex(32)
        server.saving = threading.Lock()


# One thread for each connection (they end with the program). A browser keeps spare connections
# open without asking for anything, and a server that reads one connection at a time waits on
# such a connection for ever, so the page stops loading.
socketserver.ThreadingTCPServer.daemon_threads = True
# Mac and Linux keep a just-closed port reserved for a while, so allow re-using it. Not on Windows,
# where that would let two copies share the port without noticing.
socketserver.TCPServer.allow_reuse_address = os.name != 'nt'

def main():
    try:
        server = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(Handler, directory=ROOT))
    except OSError:
        print(f'\nPort {PORT} is busy. KRONOS may already be running: open http://localhost:{PORT}/ in your browser.\n')
        sys.exit(1)
    try:
        configure(server, os.environ.get("KRONOS_DRIVE"))
    except (ImportError, OSError, ValueError):
        server.server_close()
        sys.exit("Drive saving unavailable. Check the initialized local folder and KRONOS package.")
    url = f'http://localhost:{PORT}/'
    print(f'\nKRONOS Offline, version dev\nKRONOS is running at {url}\nKeep this window open while you use it. Close it (or press Ctrl+C) to stop.\n')
    threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
