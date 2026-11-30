"""Committed publications remain successful when intent retirement fails."""

import json
import os
from pathlib import Path

import pytest

import pdcst
from pdcst import repository
from pdcst.repository import (
    AUDIO_INTENT,
    REFRESH_INTENT,
    EpisodeRepository,
    PodcastRepository,
    StoreReadError,
    clear_intent,
)


def test_refresh_retires_other_backups_after_unlink_failure(
    publication_store, monkeypatch
):
    home, episodes = publication_store
    shows = PodcastRepository(home)
    show = shows.list()[0]
    incoming = episodes.list()
    incoming[0].title = "Refreshed episode"
    unlink = EpisodeRepository._unlink
    retained = []

    def fail_episode_backup_unlink(self, path):
        if path.name.startswith(".pdcst-refresh-") and path.suffix == ".previous":
            assert path.is_file()
            retained.append(path)
            raise OSError("PRIVATE_ERROR")
        return unlink(self, path)

    class Parser:
        def get(self, *_):
            return show, incoming

    monkeypatch.setattr(EpisodeRepository, "_unlink", fail_episode_backup_unlink)
    with pytest.warns(RuntimeWarning, match="Refresh completed") as warnings:
        refreshed = pdcst.subscribe(show.feed.url, "saved.mp3", None, Parser(), shows)

    (backup,) = retained
    assert list(home.rglob(".pdcst-refresh-*")) == [backup]
    assert not list(home.rglob(REFRESH_INTENT))
    assert [str(warning.message) for warning in warnings] == [
        f"Refresh completed; backup cleanup incomplete; inspect {backup}"
    ]
    assert shows.list()[0].episodes_count == refreshed.episodes_count == 1
    assert episodes.list()[0].title == "Refreshed episode"


@pytest.mark.parametrize(
    ("rollback", "failed_directory"),
    [(False, None), (False, "root"), (True, "episodes")],
)
def test_refresh_syncs_backup_retirement_after_both_intents(
    publication_store, monkeypatch, rollback, failed_directory
):
    home, episodes = publication_store
    shows = PodcastRepository(home)
    show = shows.list()[0]
    incoming = episodes.list()
    incoming[0].title = "Refreshed episode"
    before = [repo.path.read_bytes() for repo in (episodes, shows)]
    publish_error = OSError("synthetic subscription publication failure")
    clear = repository.clear_intent
    unlink = repository.JsonRepository._unlink
    sync = repository.sync_directory
    failed_path = {"root": home, "episodes": episodes.base_dir}.get(failed_directory)
    events = []
    backups = []

    def retire_marker(path, **kwargs):
        clear(path, **kwargs)
        events.append(("marker retired", path.parent))

    def unlink_backup(self, path):
        unlink(self, path)
        if path.name.startswith(".pdcst-refresh-"):
            backups.append(path)
            events.append(("backup unlinked", path.parent))

    def sync_parent(path, **kwargs):
        if ("backup unlinked", path) in events:
            events.append(("backup sync", path))
            if path == failed_path:
                raise OSError("PRIVATE_ERROR")
        sync(path, **kwargs)

    def fail_publish(*_):
        raise publish_error

    class Parser:
        def get(self, *_):
            return show, incoming

    def subscribe():
        return pdcst.subscribe(show.feed.url, "saved.mp3", None, Parser(), shows)

    monkeypatch.setattr(repository, "clear_intent", retire_marker)
    monkeypatch.setattr(repository.JsonRepository, "_unlink", unlink_backup)
    monkeypatch.setattr(repository, "sync_directory", sync_parent)
    if rollback:
        monkeypatch.setattr(PodcastRepository, "_write_models", fail_publish)
        with pytest.warns(RuntimeWarning, match="Refresh recovery cleanup incomplete"):
            with pytest.raises(OSError) as raised:
                subscribe()
        assert raised.value is publish_error
        assert [repo.path.read_bytes() for repo in (episodes, shows)] == before
        (message,) = raised.value.__notes__
    elif failed_path is not None:
        with pytest.warns(RuntimeWarning, match="Refresh completed") as caught:
            assert subscribe().episodes_count == 1
        (warning,) = caught
        message = str(warning.message)
    else:
        assert subscribe().episodes_count == 1

    assert events == [
        ("marker retired", episodes.base_dir),
        ("marker retired", home),
        ("backup unlinked", episodes.base_dir),
        ("backup unlinked", episodes.base_dir),
        ("backup sync", episodes.base_dir),
        ("backup unlinked", home),
        ("backup sync", home),
    ]
    if failed_path is not None:
        assert "PRIVATE_ERROR" not in message
        for path in backups:
            assert (str(path) in message) == (path.parent == failed_path)
    assert not list(home.rglob(".pdcst-refresh-*"))
    assert shows.list()[0].episodes_count == (3 if rollback else 1)
    assert episodes.list()[0].title == (
        "Refactoring" if rollback else incoming[0].title
    )


@pytest.mark.parametrize("admitted", [False, True])
def test_clear_intent_retries_parent_sync_after_unlink(tmp_path, monkeypatch, admitted):
    marker = tmp_path / AUDIO_INTENT
    marker.write_text("{}", encoding="utf-8")
    real_sync = repository.sync_directory
    attempts = []

    def sync_parent(path, *, directory_fd=None):
        assert path == tmp_path
        assert not marker.exists()
        attempts.append(directory_fd)
        if len(attempts) == 1:
            raise OSError("synthetic retirement sync failure")
        if directory_fd is not None:
            assert os.path.samestat(os.fstat(directory_fd), tmp_path.stat())
        real_sync(path, directory_fd=directory_fd)

    monkeypatch.setattr(repository, "sync_directory", sync_parent)
    descriptor = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY) if admitted else None
    try:
        with pytest.raises(OSError, match="synthetic retirement sync failure"):
            clear_intent(marker, directory_fd=descriptor)
        assert not marker.exists()

        clear_intent(marker, directory_fd=descriptor)
        assert len(attempts) == 2
        if admitted:
            assert attempts == [descriptor, descriptor]
    finally:
        if descriptor is not None:
            os.close(descriptor)


def test_clear_intent_leaves_missing_destination_tree_absent(tmp_path):
    parent = tmp_path / "missing" / "episodes"

    clear_intent(parent / AUDIO_INTENT)

    assert not parent.parent.exists()


@pytest.mark.parametrize("failure", ["unlink", "sync", None])
def test_clear_intent_keeps_retirement_outcome_when_close_fails(
    tmp_path, monkeypatch, failure
):
    marker = tmp_path / AUDIO_INTENT
    marker.write_text("{}", encoding="utf-8")
    primary = OSError("synthetic retirement failure")
    unlink = repository.os.unlink
    sync = repository.sync_directory
    close = repository.os.close
    owned = None
    closed = []

    def unlink_marker(path, *, dir_fd):
        nonlocal owned
        owned = dir_fd
        if failure == "unlink":
            raise primary
        unlink(path, dir_fd=dir_fd)

    def sync_parent(path, *, directory_fd):
        if failure == "sync":
            raise primary
        sync(path, directory_fd=directory_fd)

    def close_owned(descriptor):
        close(descriptor)
        if descriptor == owned:
            closed.append(descriptor)
            raise OSError("PRIVATE_ERROR")

    with monkeypatch.context() as patch:
        patch.setattr(repository.os, "unlink", unlink_marker)
        patch.setattr(repository, "sync_directory", sync_parent)
        patch.setattr(repository.os, "close", close_owned)
        if failure:
            with pytest.raises(OSError) as raised:
                clear_intent(marker)
            assert raised.value is primary
        else:
            with pytest.warns(
                RuntimeWarning, match="Intent retired.*close failed"
            ) as caught:
                clear_intent(marker)
            assert str(marker) in str(caught[0].message)
            assert "PRIVATE_ERROR" not in str(caught[0].message)

    assert closed == [owned]
    assert marker.exists() == (failure == "unlink")


@pytest.mark.parametrize("active_exception", [False, True])
@pytest.mark.parametrize("kind", ["audio", "refresh"])
@pytest.mark.parametrize("failure", ["unlink", "sync"])
def test_committed_publication_reports_pending_cleanup(
    publication_store, monkeypatch, kind, failure, active_exception
):
    home, episodes = publication_store
    monkeypatch.setattr(pdcst.settings, "root", home)
    shows = PodcastRepository(home)
    show = shows.list()[0]
    incoming = episodes.list()
    incoming[0].title = "Updated title"
    before = episodes.path.read_bytes()
    marker_name = AUDIO_INTENT if kind == "audio" else REFRESH_INTENT
    unlink = repository.os.unlink
    sync = repository.sync_directory
    retirement = []

    def intercept_unlink(path, *args, missing_ok=False, **kwargs):
        path = Path(path)
        if path.name == marker_name:
            retirement.append(episodes.base_dir / path)
            if failure == "unlink":
                raise OSError("PRIVATE_ERROR")
        try:
            return unlink(path, *args, **kwargs)
        except FileNotFoundError:
            if not missing_ok:
                raise

    def intercept_sync(path, **kwargs):
        if failure == "sync" and retirement:
            raise OSError("PRIVATE_ERROR")
        return sync(path, **kwargs)

    # Python 3.10's pathlib caches its unlink accessor; newer Python calls
    # os.unlink dynamically. Cover both without invoking the interceptor twice.
    monkeypatch.setattr(Path, "unlink", intercept_unlink)
    monkeypatch.setattr(repository.os, "unlink", intercept_unlink)
    monkeypatch.setattr(repository, "sync_directory", intercept_sync)

    class Parser:
        def get(self, *_):
            return show, incoming

    def publish():
        if kind == "audio":

            def transfer(_url, stage, **kwargs):
                stage.write_bytes(b"new audio")

            result = episodes.download_episode(incoming[0], "saved.mp3", transfer)
            assert result == episodes.base_dir / "saved.mp3"
        else:
            result = pdcst.subscribe(show.feed.url, "saved.mp3", None, Parser(), shows)
            assert result.episodes_count == 1

    with pytest.warns(
        RuntimeWarning, match="completed.*recovery cleanup pending"
    ) as warnings:
        if active_exception:
            try:
                raise RuntimeError("earlier handled caller error")
            except RuntimeError:
                publish()
        else:
            publish()
    message = str(warnings[0].message)
    assert "PRIVATE_ERROR" not in message
    assert str(episodes.base_dir / marker_name) in message
    assert "README interrupted-publication recovery" in message
    assert "repeat" in message
    assert retirement
    assert list(home.rglob("*.previous"))
    rows = json.loads(episodes.path.read_bytes())
    if kind == "audio":
        assert rows[0]["audio_file"] == "saved.mp3"
        assert (episodes.base_dir / "saved.mp3").read_bytes() == b"new audio"
    else:
        assert rows[0]["title"] == "Updated title"
        assert json.loads(shows.path.read_bytes())[0]["episodes_count"] == 1
        assert episodes.path.read_bytes() != before
    if failure == "unlink" or kind == "refresh":
        with pytest.raises(StoreReadError, match="unresolved publication"):
            (shows if kind == "refresh" else episodes).list()


def test_pending_cleanup_without_previous_audio_names_no_backup(
    publication_store, monkeypatch
):
    home, episodes = publication_store
    monkeypatch.setattr(pdcst.settings, "root", home)
    episode = episodes.list()[0]
    assert not (episodes.base_dir / "fresh.mp3").exists()
    unlink = repository.os.unlink

    def intercept_unlink(path, *args, missing_ok=False, **kwargs):
        path = Path(path)
        if path.name == AUDIO_INTENT:
            raise OSError("PRIVATE_ERROR")
        try:
            return unlink(path, *args, **kwargs)
        except FileNotFoundError:
            if not missing_ok:
                raise

    # Python 3.10's pathlib caches its unlink accessor; newer Python calls
    # os.unlink dynamically. Cover both without invoking the interceptor twice.
    monkeypatch.setattr(Path, "unlink", intercept_unlink)
    monkeypatch.setattr(repository.os, "unlink", intercept_unlink)

    def transfer(_url, stage, **kwargs):
        stage.write_bytes(b"new audio")

    with pytest.warns(RuntimeWarning, match="recovery cleanup pending") as warnings:
        result = episodes.download_episode(episode, "fresh.mp3", transfer)
    assert result == episodes.base_dir / "fresh.mp3"
    message = str(warnings[0].message)
    assert "previous audio" not in message
    assert "None" not in message
    assert str(episodes.base_dir / AUDIO_INTENT) in message
