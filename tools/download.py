r"""Download one pinned file for the installer (fetch_fluidsynth.py, gemrb_fetch.py), on any player's machine.

get() tries Python's own HTTPS first. When Python does not trust the server's certificate, it asks the system's
curl for the same file (installer-https-clean-windows): a new Windows downloads a root certificate only when
one of its own programs first needs it, and Python reads just the ones already there, so every HTTPS download
fails with CERTIFICATE_VERIFY_FAILED. Windows' curl.exe (in System32 since Windows 10 1803) uses the system's TLS
and does trigger that. macOS ships curl too; Linux has it nearly everywhere.
The certificate is checked on both ways, and the file must match its pinned SHA-256 whichever way it came.

  download.py --selftest       offline checks (tools/release/check_downloads.py does the real downloads)
"""
import hashlib, http.client, os, shutil, ssl, subprocess, sys, tempfile, urllib.request

TIMEOUT = 60      # seconds without an answer or data
TRIES = 3         # for a connection that breaks off or times out (SourceForge does, seen 2026-12-24)
CURL_DROPPED = (18, 28, 52, 56)    # curl's exit codes for that: partial file, timeout, no answer, receive failure


class DownloadError(OSError):
    """The file could not be downloaded, or is not the pinned one; str() is a reason a player can read."""


class _Dropped(DownloadError):
    """The connection timed out or broke off: worth another try."""


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def get(url, dest, want, size=None, local=None):
    """Download `url` (or copy the file `local`) to `dest`, which appears only when its SHA-256 is `want` (and its
    size `size`, if given). Raises DownloadError."""
    tmp = dest + '.part'
    try:
        if local:
            shutil.copyfile(local, tmp)
        else:
            _download(url, tmp)
        got_size, got = os.path.getsize(tmp), sha256(tmp)
        if got != want or size not in (None, got_size):
            raise DownloadError(f'{os.path.basename(dest)} is {got_size} bytes, SHA-256 {got}, not the pinned '
                                + (f'{size} bytes, ' if size is not None else '') + f'{want}: refused')
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _download(url, tmp):
    for left in range(TRIES - 1, -1, -1):
        try:
            return _try(url, tmp)
        except _Dropped as e:
            if not left:
                raise
            print(f'  {e}; trying again')


def _try(url, tmp):
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as r, open(tmp, 'wb') as f:
            shutil.copyfileobj(r, f)
            size, got = r.headers.get('Content-Length'), f.tell()
        if size and got < int(size):           # copyfileobj takes a closed connection for the end of the file
            raise _Dropped(f'the connection to {url} broke off after {got} of {size} bytes')
        return
    except DownloadError:
        raise
    except (OSError, http.client.HTTPException) as e:      # URLError is an OSError
        why = getattr(e, 'reason', e)
        if not isinstance(why, ssl.SSLError):
            dropped = isinstance(why, (TimeoutError, ConnectionError, http.client.HTTPException))
            raise (_Dropped if dropped else DownloadError)(f'no download from {url}: {e}') from e
        err = e
    curl = find_curl()
    if not curl:
        raise DownloadError(f'no secure connection to {url}: {err}; this system has no curl to try instead')
    print("  Python does not trust the server's certificate; trying the system's own downloader (curl)")
    code, why = _curl(curl, url, tmp)
    if code in CURL_DROPPED:
        raise _Dropped(f'no download from {url}: {why}')
    if code:
        raise DownloadError(f'no secure connection to {url}: {err}; {why}')


def find_curl():
    """The system's curl, or None. On Windows System32's first: another one on PATH (Git's) brings its own TLS."""
    if os.name == 'nt':
        exe = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'curl.exe')
        if os.path.isfile(exe):
            return exe
    return shutil.which('curl')


def _curl(curl, url, tmp):
    """Download with curl; returns (exit code, what it said went wrong). -q (must be first): no ~/.curlrc, which could turn the
    certificate check off. Only options that Windows 10's first curl (7.55) knows."""
    env = dict(os.environ)
    if getattr(sys, 'frozen', False) and sys.platform.startswith('linux'):
        old = env.pop('LD_LIBRARY_PATH_ORIG', None)       # PyInstaller points it at _internal's libssl
        env.pop('LD_LIBRARY_PATH', None)
        if old:
            env['LD_LIBRARY_PATH'] = old
    r = subprocess.run([curl, '-q', '--fail', '--silent', '--show-error', '--location', '--proto', '=https',
                        '--proto-redir', '=https', '--connect-timeout', str(TIMEOUT), '--speed-limit', '1',
                        '--speed-time', str(TIMEOUT), '--output', tmp, url],
                       env=env, stdin=subprocess.DEVNULL, stderr=subprocess.PIPE)
    said = r.stderr.decode('utf-8', 'replace').strip().splitlines()    # the first line; a manual page follows it
    return r.returncode, said[0] if said else f'curl: exit code {r.returncode}'


def selftest():
    import io, urllib.error
    from unittest import mock
    body, url = b'pinned', 'https://example.invalid/f.zip'
    want = hashlib.sha256(body).hexdigest()
    cert = urllib.error.URLError(ssl.SSLCertVerificationError(1, 'certificate verify failed'))
    with tempfile.TemporaryDirectory() as d:
        dest = os.path.join(d, 'f.zip')

        def curl_writes(data, code=0):
            def run(cmd, **_k):
                assert cmd[1] == '-q' and not {'-k', '--insecure'} & set(cmd), cmd
                if not code:
                    with open(cmd[cmd.index('--output') + 1], 'wb') as f:
                        f.write(data)
                return subprocess.CompletedProcess(cmd, code, stderr=b'curl: (60) no trust')
            return run

        def case(net, run, expect, curl='curl', **kw):
            """expect: None (dest must hold body) or a text the DownloadError must have; returns curl's call count."""
            with mock.patch.object(urllib.request, 'urlopen', side_effect=net), \
                    mock.patch.object(subprocess, 'run', side_effect=run) as ran, \
                    mock.patch(__name__ + '.find_curl', return_value=curl):
                try:
                    get(url, dest, want, **kw)
                    assert expect is None, f'no error, expected {expect}'
                    with open(dest, 'rb') as f:
                        assert f.read() == body
                    os.remove(dest)
                except DownloadError as e:
                    assert expect and expect in str(e), e
            assert not [n for n in os.listdir(d) if n != 'local'], os.listdir(d)
            return ran.call_count

        def answer(data, length=None):
            r = io.BytesIO(data)
            r.headers = {'Content-Length': str(length)} if length else {}
            return r

        def ok(*_a, **_k):
            return answer(body, len(body))
        assert case(ok, curl_writes(b''), None) == 0
        assert case(ok, curl_writes(b''), None, size=len(body)) == 0
        case(ok, curl_writes(b''), 'refused', size=1)
        case(lambda *_a, **_k: answer(b'other'), curl_writes(b''), 'refused')
        # a connection that drops is tried again, TRIES times in all
        case([answer(b'pin', 6), TimeoutError('timed out'), answer(body, 6)], curl_writes(b''), None)
        case([answer(b'pin', 6) for _ in range(TRIES)], curl_writes(b''), 'broke off after 3 of 6 bytes')
        assert case(cert, curl_writes(b'', 56), 'curl: (60)') == TRIES
        # an untrusted certificate: curl, and its file is checked against the pin too
        assert case(cert, curl_writes(body), None) == 1
        assert case(cert, curl_writes(b'other'), 'refused') == 1
        assert case(cert, curl_writes(b'', 60), 'curl: (60) no trust') == 1
        assert case(cert, curl_writes(b''), 'no curl', curl=None) == 0
        # any other failure is not curl's business
        assert case(urllib.error.URLError(OSError('getaddrinfo failed')), curl_writes(body), 'getaddrinfo') == 0
        assert case(http.client.BadStatusLine('x'), curl_writes(body), 'no download') == 0
        local = os.path.join(d, 'local')
        with open(local, 'wb') as f:
            f.write(body)
        assert case(AssertionError('network used'), curl_writes(b''), None, local=local) == 0
    print('download selftest OK')
    return 0


if __name__ == '__main__':
    sys.exit(selftest() if sys.argv[1:] == ['--selftest'] else __doc__)
