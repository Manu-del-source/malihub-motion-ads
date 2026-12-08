# Format spec, measured

Every number here was taken from the reference film and is what `monitor_film.py` implements.
Canvas is 1080x1350 (4:5). The reference was 720x900, so all of it scales by 1.5.

## Stage

| element | value |
|---|---|
| canvas | 1080x1350, 30 fps |
| background | near black, vertical wash |
| accent | amber 214,138,82 |
| header x | 68 px (6.25 percent of width) |
| header kicker | tracked amber caps, small, wide letter spacing |
| header brand | white, bold, about 5 percent of frame height |
| header phrase | grey, same size, second line |
| viewport | 944x531 px, exact 16:9 |
| viewport x | 68 px, centred, 87.4 percent of width |
| viewport top | 324 px (24 percent of height) |
| viewport radius | 12 px |
| chapter bar | six pills, under the viewport |
| playhead | white, sweeps the full bar width in real time |
| footer | handle left, "Sound on" and a speaker glyph right, hairline above |

Header, viewport, chapter bar and footer are byte identical at every second of the film. Only the
viewport content changes. That is the format.

## Chapter bar

Pill width equals chapter duration times a constant. For a 31 second film with 5, 3, 5, 10, 4, 4:
the bar is 866 px of usable width, so roughly 27.9 px per second, giving 140, 84, 140, 279, 112 and
112 px. Gaps sit between pills. Total pill width plus gaps equals the bar width, so the playhead
position is honest.

Do not equalise the pills. An equal bar is a chapter list; a proportional bar is a scrubber, and the
scrubber is what makes viewers stay.

## Type rules

- Viewport type is all drawn, never a font file that came with a brand.
- Key words sit in a solid accent block that snaps to the word's own width.
- At least one line per film runs oversized and clips off the viewport edge.
- Headline type is bold sans. Body and captions are regular, grey.
- Nothing is duplicated between the stage and the viewport: the stage frames, the viewport speaks.

## Pacing

- Hard cuts between beats inside a chapter. No cross fades, no wipes, no spins.
- One animated device per beat: word swap, scale pop, type slide, partial draw, panel build.
- The first two seconds put a promise on screen, not a logo.
- The last three seconds are the wordmark, the address and silence.

## Audio

One music bed. No narration. Gain about 0.28. Fade in 0.3 seconds, fade out over the final 1.5 so the
film ends in silence.
