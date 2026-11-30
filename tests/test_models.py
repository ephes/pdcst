from types import SimpleNamespace

import pytest

from pdcst.models import Episode, Feed, Podcast


@pytest.mark.parametrize(
    "test_input,expected",
    [
        ("", ""),
        ("ba,z", "baz"),
        ("Foobar", "foobar"),
        ("foo bar", "foo_bar"),
        ("asdf?", "asdf"),
    ],
)
def test_title_for_filename(test_input, expected):
    assert expected == Podcast.title_for_filename(test_input)


@pytest.mark.parametrize(
    "file_name_pattern,expected", [("gpp_{index:04}_{title}", "gpp_0001_refactoring")]
)
def test_audio_file_name(file_name_pattern, expected, podcast, episode):
    podcast.file_name_pattern = file_name_pattern
    assert podcast.get_audio_file_name(episode) == expected


@pytest.mark.parametrize("model_fixture", ["feed", "podcast", "episode"])
def test_model_equality_defers_for_unrelated_types(request, model_fixture):
    model = request.getfixturevalue(model_fixture)
    for unrelated in (None, SimpleNamespace(**vars(model))):
        assert model.__eq__(unrelated) is NotImplemented
        assert (model == unrelated) is False
        assert (unrelated == model) is False
    assert model not in [None, object()]
    assert None not in [model]


def test_model_equality_preserves_identity_for_legacy_records(episode):
    class LegacyEpisode(Episode):
        pass

    class LegacyPodcast(Podcast):
        pass

    class LegacyFeed(Feed):
        pass

    podcast = Podcast.from_dict(episode.podcast.dict())
    episode = Episode.from_dict(episode.dict() | {"podcast": podcast})
    feed = podcast.feed
    legacy_feed = LegacyFeed.from_dict({"url": feed.url, "updated": None})
    legacy_podcast = LegacyPodcast.from_dict(
        {"feed": legacy_feed, "title": podcast.title, "episodes_count": 0}
    )
    legacy_data = episode.dict()
    legacy_data.pop("audio_media_type")
    legacy_episode = LegacyEpisode.from_dict(
        legacy_data | {"podcast": legacy_podcast, "guid": "legacy", "index": 2}
    )

    for current, legacy in (
        (feed, legacy_feed),
        (podcast, legacy_podcast),
        (episode, legacy_episode),
    ):
        assert current == legacy
        assert legacy == current
        assert current in [None, legacy]

    assert feed != Feed.from_dict(feed.dict() | {"url": "https://example.test/other"})
    assert podcast != Podcast.from_dict(podcast.dict() | {"title": "Another show"})
    assert episode != Episode.from_dict(
        episode.dict()
        | {"podcast": podcast, "audio_url": "https://example.test/other.mp3"}
    )
