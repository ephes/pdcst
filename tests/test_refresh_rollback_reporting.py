"""Rolled-back refreshes and internal stages never report a visible publication."""

import copy
import os
import stat
import warnings
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest

import pdcst
from pdcst import repository
from pdcst.download import DownloadError, download_with_progress
from pdcst.repository import (
    REFRESH_INTENT,
    EpisodeRepository,
    PodcastRepository,
    StoreWriteError,
)
from pdcst.storage import PublicationDurabilityError


def _refresh_setup(tmp_path, monkeypatch, podcast, episode):
    monkeypatch.setattr(pdcst.settings, "root", tmp_path)
    podcasts = PodcastRepository(tmp_path)
    podcasts.add(podcast)
    episodes = EpisodeRepository(tmp_path / podcast.directory)
    episodes.add(episode)
    fresh = copy.deepcopy(episode)
    fresh.title = "Refreshed"
    updated = copy.deepcopy(podcast)
    updated.episodes_count = 1

    class Parser:
        def get(self, *_):
            return updated, [fresh]

    return podcasts, episodes, Parser()


def test_oversized_refresh_writes_no_recovery_artifacts(
    tmp_path, monkeypatch, podcast, episode
):
    podcasts, episodes, _ = _refresh_setup(tmp_path, monkeypatch, podcast, episode)
    episodes_before = episodes.path.read_bytes()
    podcasts_before = podcasts.path.read_bytes()
    incoming = copy.deepcopy(episode)
    incoming.title = "x" * 4096
    updated = copy.deepcopy(podcast)
    updated.file_name_pattern = "{index}.mp3"
    writes = []
    backup = repository.JsonRepository._write_refresh_backup
    intent = repository.write_intent

    def record_backup(self, *args):
        writes.append("backup")
        return backup(self, *args)

    def record_intent(*args, **kwargs):
        writes.append("intent")
        return intent(*args, **kwargs)

    class Parser:
        def get(self, *_):
            return updated, [incoming]

    monkeypatch.setattr(
        repository, "STORE_MAX_BYTES", max(len(episodes_before), len(podcasts_before))
    )
    monkeypatch.setattr(
        repository.JsonRepository, "_write_refresh_backup", record_backup
    )
    monkeypatch.setattr(repository, "write_intent", record_intent)
    with pytest.raises(StoreWriteError, match=r"episodes\.json: size limit exceeded"):
        pdcst.subscribe(podcast.feed.url, "{index}.mp3", None, Parser(), podcasts)
    assert writes == []
    assert episodes.path.read_bytes() == episodes_before
    assert podcasts.path.read_bytes() == podcasts_before


@pytest.mark.parametrize("operation", ["subscribe", "import_list"])
@pytest.mark.parametrize("change", ["replace", "rewrite", "remove"])
def test_refresh_refuses_changed_retained_audio(
    tmp_path, monkeypatch, podcast, episode, operation, change
):
    podcasts, episodes, parser = _refresh_setup(tmp_path, monkeypatch, podcast, episode)
    episode.audio_file = "saved.mp3"
    audio = episodes.base_dir / episode.audio_file
    audio.write_bytes(b"previous")
    episodes.add(episode)
    episodes_before = episodes.path.read_bytes()
    podcasts_before = podcasts.path.read_bytes()
    replacement = tmp_path / "replacement.mp3"
    replacement.write_bytes(b"modified")
    replace_file = repository.replacement_file

    @contextmanager
    def change_audio_before_cutover(target, **kwargs):
        with replace_file(target, **kwargs) as output:
            yield output
            if target == episodes.path:
                if change == "replace":
                    replacement.replace(audio)
                elif change == "rewrite":
                    audio.write_bytes(b"modified")
                else:
                    audio.unlink()

    monkeypatch.setattr(repository, "replacement_file", change_audio_before_cutover)
    with pytest.raises(
        StoreWriteError, match="Retained audio generation changed.*retry"
    ):
        if operation == "subscribe":
            pdcst.subscribe(podcast.feed.url, "{index}.mp3", None, parser, podcasts)
        else:
            episodes.import_list(parser.get()[1])
    assert episodes.path.read_bytes() == episodes_before
    assert podcasts.path.read_bytes() == podcasts_before
    assert not list(tmp_path.rglob(".pdcst-refresh-*"))
    if change == "remove":
        assert not audio.exists()
    else:
        assert audio.read_bytes() == b"modified"


def test_rolled_back_episode_sync_failure_is_not_reported_published(
    tmp_path, monkeypatch, podcast, episode
):
    podcasts, episodes, parser = _refresh_setup(tmp_path, monkeypatch, podcast, episode)
    episodes_before = episodes.path.read_bytes()
    podcasts_before = podcasts.path.read_bytes()
    sync = os.fsync
    failed = []

    def fsync(fd):
        if (
            not failed
            and stat.S_ISDIR(os.fstat(fd).st_mode)
            and b"Refreshed" in episodes.path.read_bytes()
        ):
            failed.append(True)
            raise OSError("synthetic directory sync")
        sync(fd)

    monkeypatch.setattr(os, "fsync", fsync)
    with pytest.raises(StoreWriteError, match="rolled back") as raised:
        pdcst.subscribe(podcast.feed.url, "{title}", None, parser, podcasts)
    assert failed == [True]
    assert not isinstance(raised.value, PublicationDurabilityError)
    assert "Published" not in str(raised.value)
    assert episodes.path.read_bytes() == episodes_before
    assert podcasts.path.read_bytes() == podcasts_before
    assert not list(episodes.base_dir.glob(".pdcst-refresh-*"))


def test_rollback_restores_original_episode_file_mode(
    tmp_path, monkeypatch, podcast, episode
):
    from pdcst.storage import os as storage_os

    podcasts, episodes, parser = _refresh_setup(tmp_path, monkeypatch, podcast, episode)
    episodes.path.chmod(0o600)
    before = episodes.path.read_bytes()
    replace = storage_os.replace

    def fail_subscription(source, target, **kwargs):
        if Path(target).name == podcasts.path.name:
            raise OSError("subscription failed")
        return replace(source, target, **kwargs)

    previous_umask = os.umask(0o022)
    try:
        monkeypatch.setattr(storage_os, "replace", fail_subscription)
        with pytest.raises(OSError, match="subscription failed"):
            pdcst.subscribe(podcast.feed.url, "{title}", None, parser, podcasts)
    finally:
        os.umask(previous_umask)
    assert episodes.path.read_bytes() == before
    assert stat.S_IMODE(episodes.path.stat().st_mode) == 0o600
    assert not list(episodes.base_dir.glob(".pdcst-refresh-*"))


def test_backup_write_failure_leaves_no_recovery_file(
    tmp_path, monkeypatch, podcast, episode
):
    podcasts, episodes, parser = _refresh_setup(tmp_path, monkeypatch, podcast, episode)
    episodes_before = episodes.path.read_bytes()
    podcasts_before = podcasts.path.read_bytes()
    write = EpisodeRepository._write_refresh_backup

    def partial(self, backup, previous):
        write(self, backup, previous[:1])
        raise OSError("synthetic backup failure")

    monkeypatch.setattr(EpisodeRepository, "_write_refresh_backup", partial)
    with pytest.raises(OSError, match="synthetic backup failure"):
        pdcst.subscribe(podcast.feed.url, "{title}", None, parser, podcasts)
    assert episodes.path.read_bytes() == episodes_before
    assert podcasts.path.read_bytes() == podcasts_before
    assert not list(episodes.base_dir.glob(".pdcst-refresh-*"))


def test_pre_intent_sync_failure_retires_backups_without_marker_warning(
    tmp_path, monkeypatch, podcast, episode
):
    podcasts, episodes, parser = _refresh_setup(tmp_path, monkeypatch, podcast, episode)
    episodes_before = episodes.path.read_bytes()
    podcasts_before = podcasts.path.read_bytes()
    sync = os.fsync
    failed = []

    def fsync(fd):
        # Persistent directory sync failure once refresh backups exist, before
        # any intent marker has been written.
        if stat.S_ISDIR(os.fstat(fd).st_mode) and list(
            episodes.base_dir.glob(".pdcst-refresh-*.previous")
        ):
            assert not (episodes.base_dir / REFRESH_INTENT).exists()
            assert not (podcasts.base_dir / REFRESH_INTENT).exists()
            failed.append(True)
            raise OSError("synthetic pre-intent sync")
        sync(fd)

    monkeypatch.setattr(os, "fsync", fsync)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with pytest.raises(OSError, match="synthetic pre-intent sync"):
            pdcst.subscribe(podcast.feed.url, "{title}", None, parser, podcasts)
    assert failed
    assert [str(w.message) for w in caught] == []
    assert episodes.path.read_bytes() == episodes_before
    assert podcasts.path.read_bytes() == podcasts_before
    assert not list(episodes.base_dir.glob(".pdcst-refresh-*"))
    assert not list(podcasts.base_dir.glob(".pdcst-refresh-*"))
    assert not (episodes.base_dir / REFRESH_INTENT).exists()
    assert not (podcasts.base_dir / REFRESH_INTENT).exists()


@pytest.mark.parametrize("direct", [False, True])
def test_download_directory_sync_failure_reports_target_outcome(
    tmp_path, monkeypatch, episode, direct
):
    data = b"synthetic audio bytes"
    client = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kw: client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    200,
                    headers={"Content-Length": str(len(data))},
                    stream=httpx.ByteStream(data),
                )
            ),
            **kw,
        ),
    )
    repo = EpisodeRepository(tmp_path)
    target = tmp_path / "saved.mp3"
    target.write_bytes(b"previous audio")
    episode.audio_file = target.name
    repo.add(episode)
    before = repo.path.read_bytes()
    sync = os.fsync
    target_parent = tmp_path.stat()

    def fsync(fd):
        if os.path.samestat(os.fstat(fd), target_parent):
            raise OSError("synthetic directory sync")
        sync(fd)

    monkeypatch.setattr(os, "fsync", fsync)
    if direct:
        with pytest.raises(
            PublicationDurabilityError, match="durability uncertain"
        ) as raised:
            download_with_progress(episode.audio_url, target)
        assert raised.value.path == target
        assert target.read_bytes() == data
    else:
        with pytest.raises(
            DownloadError, match="Unable to stage audio download"
        ) as raised:
            repo.download_episode(episode, target.name, download_with_progress)
        assert ".pdcst-download-" not in str(raised.value)
        assert target.read_bytes() == b"previous audio"
    assert repo.path.read_bytes() == before
    assert not list(tmp_path.glob(".pdcst-download-*"))
    assert not list(tmp_path.glob("*.tmp"))
