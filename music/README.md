# Music

Not included in the repository: tracks are licensed assets and belong in the deployment, not in git.

Drop licence cleared mp3 or wav files here by mood:

```
music/afro/
music/calm/
music/punchy/
music/upbeat/
```

`film.json` points at one file, for example `music/upbeat/upbeat-vibrant-momentum.mp3`.

The renderer loops whatever it is given, trims it to the exact film length, applies the gain from
`--gain` (default 0.28), fades in over 0.3 seconds and fades out over the final 1.5 seconds so the
film ends in silence.

Rules: no track that needs attribution unless you carry the credit line in the captions, and no
track you have not confirmed the licence for. CC0 is safest. A CC BY track needs its credit kept
wherever the video is posted.
