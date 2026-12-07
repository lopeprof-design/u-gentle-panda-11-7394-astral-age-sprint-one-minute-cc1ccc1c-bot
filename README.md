# Astral Age — The Hooded Traveller's Star Sigil

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/lopeprof-design/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c-bot/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/lopeprof-design/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c-bot/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 60-second vertical pilot for an 80s New Age space magic fantasy series,
for make.fun's **Astral Age Sprint: One Minute of Star Magic** bounty.
Everything in it is original and made by this repository's own program:
nebula skies, chrome geometry, glowing sigils and one original character —
the hooded traveller, who opens the film on a chrome ridge under a ringed
planet and returns for the finale, staff raised, as the great sigil flares
gold over a rising sun. No real people, no borrowed clips, art, music or
characters.

## The pilot, in five shots

1. **Opening** — a ringed planet rises over a chrome ridge; the traveller
   stands beneath a sigil that ignites in the sky as a comet streaks past.
2. **The walk** — the traveller crosses a chrome plain past drifting chrome
   crystals, staff-orb glowing.
3. **The portal** — a ring of runes opens overhead; the traveller raises the
   staff and the portal answers with light.
4. **The star bridge** — aurora ribbons overhead, chrome pyramids below; the
   traveller climbs a stairway of glowing star-steps.
5. **Finale** — the great sigil flares gold over a rising sun and the
   traveller, remembered from the first shot, raises the staff to meet it.

The soundtrack is synthesised too: slow synth-pad chords (Am9 – Fmaj7 –
Cmaj7 – G6), a low drone, a pentatonic arpeggio with echo, and a soft wind
bed.

## Run it

```sh
python3 generate.py
```

`generate.py` (numpy + Pillow, both already on most machines) renders all
1,440 frames at 720×1280, synthesises the audio to `audio.wav`, and muxes
them with ffmpeg into `video.mp4` (H.264 + AAC, 60 s, vertical).

```sh
python3 generate.py --preview   # the 8 sampled stills, into preview/
```

`keyframes.jpg` is the judge's sheet: 8 stills from `video.mp4` at equal
spacing, made with the kit's exact ffmpeg commands (see RULES.txt).

`main.py` is the entry program the sandbox runs: it copies `keyframes.jpg`
to `/output/entry.png` and prints that path. Standard library only.

## License

MIT — see LICENSE.
