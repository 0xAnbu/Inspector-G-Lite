"""Engine credentials: private files outside the repository, never returned by the API."""

import json
import os
from pathlib import Path
import shutil
import tempfile
from threading import RLock

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

# Only real adapters that need credentials (R071). h8mail keys follow its own configuration names.
H8MAIL_KEYS = ('leak-lookup_pub', 'leak-lookup_priv', 'hibp', 'hunterio', 'emailrep', 'intelx_key', 'snusbase_token', 'snusbase_url', 'dehashed_email',
               'dehashed_key', 'breachdirectory_user', 'breachdirectory_pass')
# Public example key shipped (commented) in h8mail's own generated configuration; it only names breaches.
# Used whenever the user has not set their own value, so h8mail returns results without any account.
LEAKLOOKUP_PUBLIC = '1bf94ff907f68d511de9a610a6ff9263'
GHUNT_METHODS = {'companion': '2', 'oauth': '3', 'master': '4'}


class Keys(BaseModel):
    model_config = ConfigDict(extra='forbid')
    values: dict[str, str | None] = Field(max_length=len(H8MAIL_KEYS))


class GhuntLogin(BaseModel):
    model_config = ConfigDict(extra='forbid')
    method: str = Field(pattern='^(companion|oauth|master)$')
    secret: str = Field(min_length=8, max_length=20_000)


class Credentials:
    def __init__(self, root: Path):
        self.root = root / 'credentials'
        self.root.mkdir(mode=0o700, exist_ok=True)
        self.root.chmod(0o700)
        self.lock = RLock()

    @property
    def ghunt_home(self) -> Path:
        return self.root / 'ghunt-home'

    def ghunt_ready(self) -> bool:
        return (self.ghunt_home / '.malfrats' / 'ghunt' / 'creds.m').is_file()

    def h8mail(self) -> dict[str, str]:
        try:
            data = json.loads((self.root / 'h8mail.json').read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {}
        return {key: value for key, value in data.items() if key in H8MAIL_KEYS and isinstance(value, str)}

    def set_h8mail(self, changes: dict[str, str | None]) -> None:
        if set(changes) - set(H8MAIL_KEYS):
            raise HTTPException(422, 'Clave de API no admitida para h8mail.')
        with self.lock:
            current = self.h8mail()
            for key, value in changes.items():
                value = (value or '').strip()
                if any(ch in value for ch in '\r\n=;#[]') or len(value) > 500:
                    raise HTTPException(422, f'Valor no válido para {key}.')
                if value:
                    current[key] = value
                else:
                    current.pop(key, None)
            fd, temporary = tempfile.mkstemp(dir=self.root)
            with os.fdopen(fd, 'w', encoding='utf-8') as target:
                json.dump(current, target)
                target.flush()
                os.fsync(target.fileno())
            os.replace(temporary, self.root / 'h8mail.json')

    def h8mail_config(self, directory: Path) -> Path:
        keys = {'leak-lookup_pub': LEAKLOOKUP_PUBLIC} | self.h8mail()
        path = directory / 'h8mail.ini'
        path.write_text('[h8mail]\n' + ''.join(f'{key} = {value}\n' for key, value in keys.items()), encoding='utf-8')
        path.chmod(0o600)
        return path

    def status(self) -> dict:
        keys = self.h8mail()
        return {'h8mail': {key: key in keys for key in H8MAIL_KEYS}, 'h8mail_default': ['leak-lookup_pub'], 'ghunt': {'configured': self.ghunt_ready()}}

    def router(self, ghunt_login) -> APIRouter:
        api = APIRouter(prefix='/api/credentials')

        @api.get('')
        def status():
            return self.status()

        @api.put('/h8mail')
        def keys(payload: Keys):
            self.set_h8mail(payload.values)
            return self.status()

        @api.post('/ghunt')
        def login(payload: GhuntLogin):
            with self.lock:
                shutil.rmtree(self.ghunt_home, ignore_errors=True)
                self.ghunt_home.mkdir(mode=0o700)
                ghunt_login(self.ghunt_home, GHUNT_METHODS[payload.method], payload.secret)
                if not self.ghunt_ready():
                    shutil.rmtree(self.ghunt_home, ignore_errors=True)
                    raise HTTPException(422, 'GHunt no aceptó las credenciales. Comprueba el valor y el método.')
            return self.status()

        @api.delete('/ghunt', status_code=204)
        def remove():
            with self.lock:
                shutil.rmtree(self.ghunt_home, ignore_errors=True)
            return Response(status_code=204)

        return api
