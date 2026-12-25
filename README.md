# Podcast clip picker

Give it a podcast transcript. Claude picks the best moments to share on social media.

## Run it

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key    # or sign in with: ant auth login
python clip_picker.py episodes/bakery.txt
```

To use your own episode, write one line per sentence or speaker, each starting with its time:

```text
0:00 Dana: Welcome to the show.
0:05 Marcus: Thanks for having me.
```

## How it works

1. Number each line of the transcript.
2. Ask Claude for the line numbers of the best clips.
3. Drop any clip that isn't in the transcript or isn't 15 to 60 seconds long.

Claude gives line numbers instead of times, so it can't make up a time.

## Are the clips any good?

`episodes/labels.json` marks the good moments in four test episodes, and the parts to avoid, such as ads and small talk.

```bash
python evaluate.py
```

| | Good moments found | Clips with an ad or filler |
|---|---|---|
| Without AI (longest answers to questions) | 8 of 12 | 7 of 11 |
| Claude | not run yet | |

The test episodes are short and made up, and "good" is a judgment call, so this is a first check, not proof.

## Files

- `clip_picker.py`: picks the clips
- `evaluate.py`: scores them
- `test_clip_picker.py`: free tests, run with `pytest`
- `episodes/`: test transcripts and labels

Built with Claude Code.
