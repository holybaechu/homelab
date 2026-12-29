#!/usr/bin/env python3
from contextlib import closing, contextmanager
import hashlib
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time

DATABASES = {'headscale': ['db.sqlite'], 'pocket-id': ['pocket-id.db', 'francis.db']}
EXCLUDES = ['*/node_modules', '*/__pycache__', '*/.venv', '*/.cache']


def file_state(path):
    try:
        stat = path.lstat()
    except FileNotFoundError:
        return None
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


@contextmanager
def open_sqlite(path, temporary):
    source = None
    try:
        source = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=5)
        source.execute('SELECT count(*) FROM sqlite_schema').fetchone()
    except sqlite3.Error as error:
        if source is not None:
            source.close()
        if error.sqlite_errorcode not in (sqlite3.SQLITE_CANTOPEN, sqlite3.SQLITE_READONLY_DIRECTORY):
            raise
    else:
        with closing(source):
            yield source
        return

    # A dormant WAL database on a read-only mount cannot create its shared memory.
    wal = path.with_name(path.name + '-wal')
    shm = path.with_name(path.name + '-shm')
    watched = (path, path.parent, wal, shm)
    before = tuple(map(file_state, watched))
    if before[0] is None or before[3] is not None or (before[2] is not None and before[2][2] != 0):
        raise RuntimeError('SQLite fallback requires a dormant WAL database')
    with tempfile.TemporaryDirectory(dir=temporary) as isolated:
        copied = Path(isolated) / 'database.sqlite'
        shutil.copyfile(path, copied)
        with copied.open('rb') as handle:
            header = handle.read(100)
            handle.seek(0)
            expected = hashlib.file_digest(handle, 'sha256').digest()
        with path.open('rb') as handle:
            actual = hashlib.file_digest(handle, 'sha256').digest()
        if header[18:20] != b'\x02\x02' or expected != actual or tuple(map(file_state, watched)) != before:
            raise RuntimeError('SQLite source changed or was not in WAL mode')
        with closing(sqlite3.connect(copied, timeout=5)) as source:
            yield source


def capture(volume, recovery, output):
    deadline = time.monotonic() + 3600
    with tempfile.TemporaryDirectory() as temporary:
        temporary = Path(temporary)
        args = ['tar', '--xattrs', '--xattrs-include=*', '--acls', '--numeric-owner',
                '--anchored', '-cf', '-', *['--exclude=' + p for p in EXCLUDES]]
        for name in DATABASES.get(volume.name, []):
            path = volume / name
            archived = f'{volume.name}/{name}'
            if path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
                raise RuntimeError('Missing or invalid SQLite database')
            target = temporary / f'snapshot-{name}'
            # A paged backup restarts every step on an idle WAL database read through read-only shared memory.
            with open_sqlite(path, temporary) as db, closing(sqlite3.connect(target)) as copy:
                db.backup(copy)
                if copy.execute('PRAGMA quick_check').fetchone() != ('ok',):
                    raise RuntimeError('SQLite integrity check failed')
            shutil.copystat(path, target)
            os.chown(target, path.stat().st_uid, path.stat().st_gid)
            args.extend([f'--transform=flags=r;s,^{target.name}$,{archived},',
                         *[f'--exclude={archived}{suffix}' for suffix in ('', '-wal', '-shm')],
                         '-C', str(temporary), target.name])
        if volume.name not in (*DATABASES, 'headscale-gateway'):
            raise ValueError('Unknown backup volume')
        args.extend(['-C', str(volume.parent), volume.name])
        if recovery.exists():
            shutil.copytree(recovery, temporary / 'recovery', ignore=lambda _, names: [n for n in names if n.startswith('.')])
            args.extend(['-C', str(temporary), 'recovery'])
        with subprocess.Popen(args, stdout=output, stderr=subprocess.DEVNULL, start_new_session=True) as producer:
            try:
                status = producer.wait(timeout=max(1, deadline - time.monotonic()))
                if status:
                    print(f'File archive failed (exit {status})', file=sys.stderr)
                    raise RuntimeError('File capture changed or failed')
            finally:
                if producer.poll() is None:
                    os.killpg(producer.pid, signal.SIGKILL)
                    producer.wait()


def interrupted(*_):
    raise InterruptedError


if __name__ == '__main__':
    os.umask(0o077)
    signal.signal(signal.SIGTERM, interrupted)
    try:
        capture(Path(sys.argv[1]), Path('/recovery'), sys.stdout.buffer)
    except BaseException as error:
        detail = ''
        if isinstance(error, sqlite3.Error):
            detail = ' (' + getattr(error, 'sqlite_errorname', 'SQLITE_UNKNOWN') + ')'
        print('Online backup failed: ' + type(error).__name__ + detail, file=sys.stderr)
        sys.exit(1)
