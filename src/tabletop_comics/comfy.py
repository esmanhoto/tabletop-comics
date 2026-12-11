import hashlib
import time
import uuid
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import requests

UPLOAD_SUBFOLDER = "tabletop-comics"


class ComfyError(RuntimeError):
    pass


@dataclass
class Result:
    prompt_id: str
    images: list[bytes]
    seconds: float | None
    error: str | None = None


class Comfy:
    def __init__(self, url: str):
        self.url = url.rstrip("/")
        self.client_id = str(uuid.uuid4())
        self._uploaded: dict[Path, str] = {}

    def upload(self, path: Path) -> str:
        path = path.resolve()
        if path not in self._uploaded:
            data = path.read_bytes()
            name = f"{path.stem}-{hashlib.sha256(data).hexdigest()[:10]}{path.suffix}"
            response = requests.post(
                f"{self.url}/upload/image",
                files={"image": (name, data)},
                data={"subfolder": UPLOAD_SUBFOLDER, "overwrite": "true"},
                timeout=120,
            )
            response.raise_for_status()
            info = response.json()
            self._uploaded[path] = f"{info['subfolder']}/{info['name']}" if info.get("subfolder") else info["name"]
        return self._uploaded[path]

    def queue(self, workflow: dict) -> str:
        response = requests.post(f"{self.url}/prompt", json={"prompt": workflow, "client_id": self.client_id}, timeout=60)
        if response.status_code != 200:
            raise ComfyError(f"ComfyUI rejected the workflow: {response.text[:2000]}")
        return response.json()["prompt_id"]

    def wait(self, prompt_ids: Iterable[str], poll_seconds: float = 2.0) -> Iterator[Result]:
        pending = list(prompt_ids)
        while pending:
            for prompt_id in list(pending):
                entry = requests.get(f"{self.url}/history/{prompt_id}", timeout=60).json().get(prompt_id)
                if not entry or entry.get("status", {}).get("completed") is None:
                    continue
                pending.remove(prompt_id)
                yield self._result(prompt_id, entry)
            if pending:
                time.sleep(poll_seconds)

    def _result(self, prompt_id: str, entry: dict) -> Result:
        status = entry["status"]
        seconds = _run_seconds(status)
        if status.get("status_str") != "success":
            return Result(prompt_id, [], seconds, error=_error_text(status))
        images = [
            self._fetch(image)
            for output in entry.get("outputs", {}).values()
            for image in output.get("images", [])
            if image.get("type") == "output"
        ]
        return Result(prompt_id, images, seconds)

    def _fetch(self, image: dict) -> bytes:
        params = {"filename": image["filename"], "subfolder": image.get("subfolder", ""), "type": image["type"]}
        response = requests.get(f"{self.url}/view", params=params, timeout=120)
        response.raise_for_status()
        return response.content


def _run_seconds(status: dict) -> float | None:
    stamps = {name: data.get("timestamp") for name, data in status.get("messages", []) if isinstance(data, dict)}
    start = stamps.get("execution_start")
    end = stamps.get("execution_success") or stamps.get("execution_error")
    return (end - start) / 1000 if start and end else None


def _error_text(status: dict) -> str:
    for name, data in status.get("messages", []):
        if name == "execution_error" and isinstance(data, dict):
            return f"{data.get('node_type')}: {data.get('exception_message', '').strip()}"
    return status.get("status_str") or "unknown error"
