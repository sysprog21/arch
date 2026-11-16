"""Run with python3 tests/test_sync.py; no network access needed."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    repo = root / "repo"
    repo.mkdir()
    shutil.copy2(Path(__file__).resolve().parents[1] / "sync.sh", repo)
    curl = root / "curl"
    curl.write_text('#!/bin/sh\necho curl >> "$SYNC_CALLS"\n'
                    'case "$*" in *User/jserv.page*)\n'
                    '  if [ "${SYNC_SECOND_STATUS:-0}" != 0 ]; then exit "$SYNC_SECOND_STATUS"; fi;;\n'
                    'esac\n'
                    'cat "$SYNC_FIXTURE"\nexit "${SYNC_STATUS:-0}"\n')
    curl.chmod(0o755)
    gh = root / 'gh'
    gh.write_text('#!/bin/sh\necho "gh $*" >> "$SYNC_CALLS"\n'
                  'exit "${GH_STATUS:-0}"\n')
    gh.chmod(0o755)
    fixture = root / "source.page"
    calls = root / 'calls'
    env = dict(os.environ, PATH=f"{root}:{os.environ['PATH']}",
               SYNC_FIXTURE=str(fixture), SYNC_CALLS=str(calls))

    def run(*args):
        return subprocess.run([str(repo / "sync.sh"), *args], cwd=root, env=env,
                              capture_output=True, text=True)

    fixture.write_text('---\ntitle: Test\n...\n'
                       '[Instructor](/User/jserv) [Schedule](/arch/schedule) '
                       '[Wiki](/other) $\\to$\n'
                       '[Course Introduction](https://example.com)\n')
    result = run('--update-only')
    assert result.returncode == 0, result.stderr
    page = (repo / "index.md").read_text()
    assert 'layout: default\npermalink: /\nwiki: /arch/schedule\n---' in page
    assert '[Instructor]({{ site.baseurl }}/User/jserv)' in page
    assert '[Schedule]({{ site.baseurl }}/)' in page
    assert '[Wiki](https://wiki.csie.ncku.edu.tw/other) &rarr;' in page
    assert '[Course Introduction](https://docs.google.com/presentation/' in page
    assert 'permalink: /User/jserv/' in (repo / 'User/jserv.md').read_text()
    assert not (root / 'index.md').exists()
    assert calls.read_text().splitlines() == ['curl', 'curl']
    assert '--- index.md (previous)' in result.stdout
    assert '+++ index.md (updated)' in result.stdout

    before = (repo / 'index.md').stat()
    result = run('--update-only')
    assert result.returncode == 0, result.stderr
    assert 'Unchanged: index.md' in result.stdout
    assert 'Unchanged: User/jserv.md' in result.stdout
    assert (repo / 'index.md').stat().st_mtime_ns == before.st_mtime_ns
    assert (repo / 'index.md').stat().st_ino == before.st_ino

    fixture.write_text(fixture.read_text() + 'New wiki line\n')
    profile = (repo / 'User/jserv.md').read_text()
    env['SYNC_SECOND_STATUS'] = '22'
    result = run('--update-only')
    assert result.returncode != 0
    assert (repo / 'index.md').read_text() == page
    assert (repo / 'User/jserv.md').read_text() == profile
    assert not list(repo.glob('.sync.*'))
    del env['SYNC_SECOND_STATUS']
    result = run('--update-only')
    assert result.returncode == 0, result.stderr
    assert '+New wiki line' in result.stdout
    page = (repo / 'index.md').read_text()
    assert page.endswith('New wiki line\n')

    for content, status in [('not YAML\n...\n', '0'),
                            ('---\ntitle: Missing terminator\n', '0'),
                            ('---\ntitle: Partial download\n...\n', '22')]:
        fixture.write_text(content)
        env['SYNC_STATUS'] = status
        assert run('--update-only').returncode != 0
        assert (repo / 'index.md').read_text() == page
        assert not list(repo.glob('index.md.*'))
        assert not list(repo.glob('.sync.*'))

    calls.write_text('')
    result = run()
    assert result.returncode == 0, result.stderr
    assert 'queued for main' in result.stdout
    assert calls.read_text().splitlines() == ['gh workflow run pages.yml --ref main']
    assert (repo / 'index.md').read_text() == page

    env['GH_STATUS'] = '1'
    result = run()
    assert result.returncode != 0
    assert 'queued' not in result.stdout
    assert 'Check GitHub Actions before retrying' in result.stderr

    calls.write_text('')
    for args in [('--unknown',), ('--publish',), ('--update-only', 'extra')]:
        result = run(*args)
        assert result.returncode != 0
        assert 'Usage:' in result.stderr
    assert calls.read_text() == ''

print('sync checks passed')
