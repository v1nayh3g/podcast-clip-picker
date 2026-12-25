"""Check how good the picks are, using episodes where the answers are known.

Usage: python evaluate.py
"""
import json

from clip_picker import Clip, clip_times, is_valid, pick_clips, read_transcript


def overlap(lines, clip, moment):
    """How well a clip matches a labeled moment: 0 is not at all, 1 is exactly."""
    a_start, a_end = clip_times(lines, clip.first_line, clip.last_line)
    b_start, b_end = clip_times(lines, *moment)
    shared = min(a_end, b_end) - max(a_start, b_start)
    return max(0, shared) / (max(a_end, b_end) - min(a_start, b_start))


def score(lines, clips, labels):
    """Count the good moments found, and the clips that include an ad or filler."""
    found = sum(any(overlap(lines, clip, m) >= 0.5 for clip in clips) for m in labels["good"])
    bad = sum(any(overlap(lines, clip, m) > 0 for m in labels["bad"]) for clip in clips)
    return found, bad


def pick_without_ai(lines):
    """A simple rival: take the 3 longest answers to a question."""
    def length(clip):
        start, end = clip_times(lines, clip.first_line, clip.last_line)
        return end - start

    options = []
    for first, (_, text) in enumerate(lines, 1):
        if "?" in text:
            clips = [Clip(first_line=first, last_line=last, title="", reason="") for last in range(first, len(lines) + 1)]
            options += [clip for clip in clips if is_valid(lines, clip)][-1:]  # the longest one that fits

    chosen = []
    for clip in sorted(options, key=length, reverse=True):
        if all(clip.first_line > c.last_line or clip.last_line < c.first_line for c in chosen):
            chosen.append(clip)
    return chosen[:3], 0


def evaluate(name, picker):
    found = bad = picked = total = cost = 0
    for episode, labels in json.load(open("episodes/labels.json")).items():
        lines = read_transcript(f"episodes/{episode}.txt")
        clips, price = picker(lines)
        good_found, bad_picks = score(lines, clips, labels)
        found, bad, picked = found + good_found, bad + bad_picks, picked + len(clips)
        total, cost = total + len(labels["good"]), cost + price
    print(f"{name}: found {found} of {total} good moments, {bad} of {picked} clips had an ad or filler, ${cost:.3f}")


if __name__ == "__main__":
    evaluate("Without AI", pick_without_ai)
    evaluate("Claude", pick_clips)
