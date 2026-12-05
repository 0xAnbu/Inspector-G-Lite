"""Engine preferences set from Configuración; stored next to the private data, outside cases."""

import json
import os
from pathlib import Path
import tempfile
from threading import RLock

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, StrictBool


class Values(BaseModel):
    model_config = ConfigDict(extra='forbid')
    # Without a platform list, Sherlock checks all its sites and Maigret its N most popular ones.
    maigret_top_sites: int = Field(default=500, ge=50, le=3000)
    wmn_nsfw: StrictBool = False
    phone_region: str = Field(default='ES', pattern='^[A-Z]{2}$')


class Preferences:
    def __init__(self, root: Path):
        self.path = root / 'preferences.json'
        self.lock = RLock()

    def get(self) -> Values:
        try:
            return Values.model_validate_json(self.path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return Values()

    def set(self, values: Values) -> Values:
        with self.lock:
            fd, temporary = tempfile.mkstemp(dir=self.path.parent)
            with os.fdopen(fd, 'w', encoding='utf-8') as target:
                json.dump(values.model_dump(), target)
            os.replace(temporary, self.path)
        return values

    def router(self) -> APIRouter:
        api = APIRouter(prefix='/api/preferences')

        @api.get('')
        def read() -> Values:
            return self.get()

        @api.put('')
        def write(payload: Values) -> Values:
            return self.set(payload)

        return api
