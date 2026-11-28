from pathlib import Path

from fastapi import FastAPI, HTTPException
from starlette.responses import FileResponse
from starlette.staticfiles import StaticFiles

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; "
    "form-action 'self'; base-uri 'self'"
)


def mount_journal(app: FastAPI, directory: Path) -> None:
    app.mount("/assets", StaticFiles(directory=directory / "assets"), name="journal-assets")

    @app.get("/{path:path}", include_in_schema=False)
    def index(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/") or Path(path).suffix:
            raise HTTPException(404)
        return FileResponse(directory / "index.html")
