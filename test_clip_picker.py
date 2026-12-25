"""Run with: pytest. These tests are free and don't call Claude."""
import json
from types import SimpleNamespace

import pytest

from clip_picker import Clip, Clips, clip_times, is_valid, pick_clips, read_transcript
from evaluate import pick_without_ai, score

LABELS = json.load(open("episodes/labels.json"))


def clip(first, last):
    return Clip(first_line=first, last_line=last, title="", reason="")


def fake_claude(clips, stop_reason="end_turn"):
    reply = SimpleNamespace(stop_reason=stop_reason, parsed_output=Clips(clips=clips),
                            usage=SimpleNamespace(input_tokens=1000, output_tokens=100))
    return SimpleNamespace(messages=SimpleNamespace(parse=lambda **request: reply))


def test_reads_times(tmp_path):
    file = tmp_path / "a.txt"
    file.write_text("0:05 Hi\n\n1:02:03 Bye\n")
    lines = read_transcript(file)
    assert lines == [(5, "Hi"), (3723, "Bye")]
    assert clip_times(lines, 1, 1) == (5, 3723)


def test_drops_clips_that_break_the_rules():
    lines = [(0, "a"), (20, "b"), (25, "c"), (100, "d")]
    picks = [clip(1, 1), clip(2, 2), clip(1, 3), clip(0, 1), clip(2, 1), clip(4, 9)]
    clips, cost = pick_clips(lines, fake_claude(picks))
    assert clips == [clip(1, 1)]
    assert cost == pytest.approx(0.006)


def test_stops_if_claude_does_not_finish():
    with pytest.raises(RuntimeError):
        pick_clips([(0, "a")], fake_claude([], "max_tokens"))


@pytest.mark.parametrize("episode", LABELS)
def test_labels_and_scoring(episode):
    lines, labels = read_transcript(f"episodes/{episode}.txt"), LABELS[episode]
    good = [clip(*m) for m in labels["good"]]
    assert all(is_valid(lines, c) for c in good)
    assert score(lines, good, labels) == (3, 0)
    assert score(lines, [clip(*m) for m in labels["bad"]], labels) == (0, 3)
    assert score(lines, [], labels) == (0, 0)
    assert all(is_valid(lines, c) for c in pick_without_ai(lines)[0])
