"""Local build and preview entry points. Run these from the repository root."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from watchfiles import DefaultFilter, run_process

from generator.builder import Builder


def build():
    builder = Builder()
    builder.build()
    print(f"Built {builder.output_folder}")


def _serve_once():
    builder = Builder()
    builder.build()
    handler = partial(SimpleHTTPRequestHandler, directory=builder.output_folder)
    with ThreadingHTTPServer(("127.0.0.1", 5001), handler) as server:
        print("Preview at http://127.0.0.1:5001/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def serve():
    # The builder writes inside blog/. Only source edits should restart the preview.
    root = Path.cwd()
    sources = DefaultFilter(ignore_paths=[Builder().output_folder])

    def is_source(change, path):
        parts = Path(path).relative_to(root).parts
        return (
            len(parts) > 1
            and all(not part.startswith(".") for part in parts)
            and sources(change, path)
        )

    run_process(root / "blog", root / "generator", target=_serve_once, watch_filter=is_source)
