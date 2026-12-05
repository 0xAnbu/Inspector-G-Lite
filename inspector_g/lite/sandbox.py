from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import os
from pathlib import Path
import selectors
import signal
import subprocess
import tempfile
from threading import Event
from time import monotonic

BWRAP = Path('/usr/bin/bwrap')
PRLIMIT = Path('/usr/bin/prlimit')
PYTHON = Path('/usr/bin/python3')


@dataclass(frozen=True)
class Result:
    out: bytes
    err: bytes
    state: str
    code: int


class Sandbox:
    """Offline-only namespace runner. User data is never part of its mount plan."""

    def __init__(self, data: Path, *, container: bool = False):
        self.data = data
        self.container = container
        self.error = self._probe()

    def _probe(self) -> str | None:
        if self.container:
            return 'Aislamiento de motores no verificado en Docker.'
        if not all(os.access(path, os.X_OK) for path in (BWRAP, PRLIMIT, PYTHON)):
            return 'Instala bubblewrap, util-linux y Python del sistema.'
        try:
            with tempfile.TemporaryDirectory(dir=self.data) as area:
                secret = Path(area) / 'control'
                secret.touch()
                check = ('from pathlib import Path; import os, resource, sys; '
                         'assert not Path(sys.argv[1]).exists(); '
                         'assert os.readlink("/proc/self/ns/net") != sys.argv[2]; '
                         'assert resource.getrlimit(resource.RLIMIT_CORE) == (0, 0); print("ok")')
                result = self.run([str(PYTHON), '-I', '-c', check, str(secret),
                                   os.readlink('/proc/self/ns/net')], timeout=4, maximum=8192)
            if result.state == 'exited' and result.code == 0 and result.out == b'ok\n':
                return None
        except OSError:
            pass
        return 'No se pudo verificar el aislamiento Linux; no se ejecutarán motores.'

    def run(self, args: Sequence[str], *, binds: Mapping[Path, str] | None = None,
            cancel: Event | None = None, timeout: int = 20, maximum: int = 2 * 1024 * 1024,
            address_space: int = 512 * 1024 * 1024, network: bool = False,
            writable: Mapping[Path, str] | None = None, stdin: bytes | None = None) -> Result:
        command = [str(BWRAP), '--unshare-all', '--unshare-user', '--disable-userns',
                   '--die-with-parent', '--new-session',
                   '--cap-drop', 'ALL', '--clearenv', '--setenv', 'PATH', '/usr/bin', '--setenv', 'HOME', '/tmp',
                   '--setenv', 'LC_ALL', 'C.UTF-8', '--setenv', 'NO_COLOR', '1', '--setenv', 'OPENBLAS_NUM_THREADS', '1']
        for path in ('/usr/bin', '/usr/lib', '/usr/lib64', '/usr/share/perl', '/bin', '/lib', '/lib64'):
            src = Path(path)
            if src.is_symlink():
                command += ['--symlink', os.readlink(src), path]
            elif src.exists():
                command += ['--ro-bind', path, path]
        if any(self.data.is_relative_to(Path(p)) for p in ('/usr/bin', '/usr/lib', '/usr/lib64', '/usr/share/perl')):
            command += ['--tmpfs', str(self.data)]
        if network:
            # Engines whose function is querying public sources: network only, never host files or data.
            command.insert(command.index('--unshare-all') + 1, '--share-net')
            for name in ('/etc/resolv.conf', '/etc/hosts', '/etc/nsswitch.conf', '/etc/ssl', '/etc/ca-certificates'):
                if Path(name).exists():
                    command += ['--ro-bind', str(Path(name).resolve()), name]
        command += ['--proc', '/proc', '--dev', '/dev', '--size', str(16 * 1024 * 1024), '--tmpfs', '/tmp',
                    '--dir', '/work', '--chdir', '/work']
        for source, target in (binds or {}).items():
            command += ['--ro-bind', str(source), target]
        for source, target in (writable or {}).items():
            command += ['--bind', str(source), target]
        command += ['--', str(PRLIMIT), '--core=0', f'--as={address_space}', '--data=268435456',
                    '--nproc=256', '--nofile=64',
                    f'--cpu={timeout + 1}', f'--fsize={maximum}', '--', *args]
        if cancel is not None and cancel.is_set():
            return Result(b'', b'', 'cancelled', -1)
        state = 'exited'
        data = (bytearray(), bytearray())
        with subprocess.Popen(command, env={'PATH': '/usr/bin'}, stdin=subprocess.DEVNULL if stdin is None else subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, start_new_session=True, umask=0o077) as proc, \
                selectors.DefaultSelector() as streams:
            assert proc.stdout is not None and proc.stderr is not None
            if stdin is not None and proc.stdin is not None:
                try:
                    proc.stdin.write(stdin)
                    proc.stdin.close()
                except BrokenPipeError:
                    pass
            streams.register(proc.stdout, selectors.EVENT_READ, 0)
            streams.register(proc.stderr, selectors.EVENT_READ, 1)
            deadline = monotonic() + timeout
            try:
                while streams.get_map() or proc.poll() is None:
                    if cancel is not None and cancel.is_set():
                        state = 'cancelled'
                        break
                    if monotonic() >= deadline:
                        state = 'timeout'
                        break
                    for key, _ in streams.select(0.05):
                        left = maximum - len(data[0]) - len(data[1])
                        piece = os.read(key.fd, min(left + 1, 65536))
                        if not piece:
                            streams.unregister(key.fileobj)
                            continue
                        data[key.data].extend(piece[:left])
                        if len(piece) > left:
                            state = 'output_limit'
                            break
                    if state == 'output_limit':
                        break
            finally:
                if proc.poll() is None:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                code = proc.wait()
        return Result(bytes(data[0]), bytes(data[1]), state, code)
