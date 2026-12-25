"""Pick the best short clips from a podcast transcript with Claude.

Usage: python clip_picker.py episodes/bakery.txt
"""
import sys

import anthropic
from pydantic import BaseModel

MODEL = "claude-opus-5-6"
INPUT_PRICE, OUTPUT_PRICE = 4, 20  # dollars per million tokens
MIN_SECONDS, MAX_SECONDS = 15, 60

PROMPT = f"""Pick the 3 best clips from this podcast transcript to share on social media.

A good clip makes sense to someone who has never heard the show. It tells a story,
surprises them, or gives them advice they can use. Include any question or setup they need.
Skip ads, small talk, introductions and goodbyes.

Each clip must last {MIN_SECONDS} to {MAX_SECONDS} seconds. A line ends when the next one starts.
Clips must not overlap. Pick fewer than 3 if the rest aren't good."""


class Clip(BaseModel):
    first_line: int
    last_line: int
    title: str
    reason: str


class Clips(BaseModel):
    clips: list[Clip]


def read_transcript(path):
    """Turn lines like '1:05 Dana: Hello' into a list of (seconds, text)."""
    lines = []
    for row in open(path, encoding="utf-8"):
        if row.strip():
            time, text = row.strip().split(" ", 1)
            seconds = 0
            for part in time.split(":"):
                seconds = seconds * 60 + int(part)
            lines.append((seconds, text))
    return lines


def clip_times(lines, first, last):
    """Start and end of a clip, in seconds. Line numbers start at 1."""
    start = lines[first - 1][0]
    end = lines[last][0] if last < len(lines) else lines[-1][0] + 5  # guess the final line's length
    return start, end


def is_valid(lines, clip):
    """Is the clip really in the transcript, and the right length?"""
    if not 1 <= clip.first_line <= clip.last_line <= len(lines):
        return False
    start, end = clip_times(lines, clip.first_line, clip.last_line)
    return MIN_SECONDS <= end - start <= MAX_SECONDS


def pick_clips(lines, client=None):
    """Ask Claude for clips. Returns the valid ones and the cost in dollars."""
    client = client or anthropic.Anthropic()
    numbered = "\n".join(f"{n}. [{seconds}s] {text}" for n, (seconds, text) in enumerate(lines, 1))
    reply = client.messages.parse(
        model=MODEL,
        max_tokens=16000,
        system=PROMPT,
        messages=[{"role": "user", "content": numbered}],
        output_format=Clips,
    )
    if reply.stop_reason != "end_turn":
        raise RuntimeError(f"Claude stopped early: {reply.stop_reason}")
    cost = (reply.usage.input_tokens * INPUT_PRICE + reply.usage.output_tokens * OUTPUT_PRICE) / 1_000_000
    return [clip for clip in reply.parsed_output.clips if is_valid(lines, clip)], cost


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    lines = read_transcript(sys.argv[1])
    clips, cost = pick_clips(lines)
    for clip in clips:
        start, end = clip_times(lines, clip.first_line, clip.last_line)
        print(f"{start // 60}:{start % 60:02} to {end // 60}:{end % 60:02}  {clip.title}\n  {clip.reason}\n")
    print(f"Cost: ${cost:.3f}")
