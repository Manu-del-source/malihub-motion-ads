# MaliHub Video Marketing, full playbook

Companion to the skill `malihub-video-marketing`. Read this before producing a job.
Renderer: `malihub-skill/malihub_video.py` (relative to the workspace root).

## Audience modes

Buyer is the default. The viewer is a Kenyan shopper who has never used malihubke.online,
and the job is to get them to tap the listing and buy.

Seller mode is for the small trader who should list stock on MaliHub. Pick it only when the
user says seller, sellers, sign up, recruit sellers, or asks for a video to get more sellers.

A batch can mix modes, one folder per listing.

## Brand facts, use exactly, do not embellish

- MaliHub Kenya, https://malihubke.online. An online marketplace connecting buyers with
  independent sellers across Kenya. Categories: furniture, electronics, fashion, home
  appliances, phones.
- Buyers browse listings. Sellers are verified. Checkout runs on Paystack and is M-Pesa friendly.
- Currency is KES with thousands separators, always: KES 24,500. Never dollars, never 24.5k.
- Audience is Kenyan shoppers on mobile: vertical 9:16, big legible text, price on screen,
  readable with the sound off.
- Public support number +254****7261 may appear in copy. Never the owner's personal number.
- The action is always buy on malihubke.online. Seller mode ends on listing as a seller.

## Hard rules

- This skill never posts. Files only. Facebook is the only connected account (MaliHub Kenya
  page, id 1436405259557528) and each post needs the owner's explicit yes per post, outside
  this skill. Instagram, X and TikTok are manual uploads. Never imply auto-posting.
- Price, product facts, condition, stock, delivery and discounts come only from the supplied
  listing. Missing price or URL: ask once, then wait.
- No em dash, no en dash, anywhere in any file.
- No corporate fluff, no AI-sounding lines, no fake urgency. Max two emoji per caption, none
  in the video text.
- Say M-Pesa because checkout is Paystack and M-Pesa friendly. Say pay on delivery only when
  the listing itself states it.

## Step 1, get the facts

From a URL, read the listing page and take the exact product name, price in KES, listing URL
and product photos. From a supplied description, use exactly what the user gave. Photos come
from attached paths, downloads off the listing page, or the listing's own image URLs. Never
swap in a stock photo that is not from the listing.

## Step 2, shot list

Buyer mode, eight scenes, 20 to 30 seconds. Scene length is not decided here: the brief
records the job each scene is doing (its `role`) and `beat_sync.py` sets the length and the
cut point against the music. What you write in `duration` is only the starting point.

1. hook, 1.0 to 1.8s. The strongest frame, one line, max 6 words. On screen before 2s, muted,
   no logo intro, no welcome. Two hook cuts back to back is the strongest opening: one idea,
   one beat, then the payoff.
2. product, 3 to 5s. Exact listing name plus the one fact that decides the tap: category,
   condition, verified seller, area.
3. price, 3 to 5s. The KES price pill. The number needs air, never a flash.
4. detail, 1.2 to 2.2s. One spec or one honest benefit, quick.
5. montage, 1.0 to 1.8s. Texture from the footage, fastest cuts in the piece.
6. buy, 2.4 to 3.6s. One line, e.g. Tap the listing. Pay with M-Pesa. Only if that is true.
7. end, 4 to 5s. Call to action, the exact listing URL on the white plate, price pill. Static.

Seller mode:

1. hook from the trader's own reality, e.g. You already have the stock, or Your customers are
   already online.
2. product: reach, buyers across Kenya browse MaliHub listings.
3. price: trust, verified sellers, checkout on Paystack, M-Pesa friendly. Use `demote` so no
   number is implied where there is no price.
4. detail: one line on how simple listing is. No promises about sales volume.
5. end card: List it on malihubke.online, URL plate, no price pill.

Text limits per scene: headline 42 characters, sub 60, kicker 18 (category, HOW IT WORKS,
FOR SELLERS).

## Making it stop the thumb, the eye rules

A clean cut is not enough. The cover frame and the first second decide whether anyone watches,
so these are part of the render, not a nice-to-have:

- Punch in on every cut. Each segment carries a `zoom`: 1.30 on the hook, 1.26 on product,
  1.18 on price, 1.14 on detail, 1.10 on montage, 1.06 on buy. A full-page screen capture has
  the product floating in white space at 1.0; the punch-in puts it full width. Never zoom past
  2.2 or the capture goes soft.
- The hook is a plate, not a caption. The first scene's headline is drawn at up to 164px on a
  solid brand amber block with dark ink, so it reads at a glance and with the sound off. Every
  other scene keeps white type with a stroke, so nothing competes with the opener.
- The hook lands in 1.6s. Two short hook cuts, one idea each, then the payoff. Never hold a
  single hook for the whole first two seconds.
- The cover frame carries the promise. `thumbnail.jpg` is not a bare frame: the chosen hook
  line is set big on the amber plate and the price sits above it in an ink pill. That is what
  the feed actually shows before anyone taps play.
- Price is its own hold with air around it. No copy stacked on top of the number.

## Pacing rules, why the cuts are uneven

Equal slices are what made the old cut feel safe. Every role has hard bounds the planner will
not cross, and the scene's own job decides where inside them it lands:

| role | min | max | starting point | source ramp |
|---|---|---|---|---|
| hook | 1.0 | 1.8 | 1.4 | 1.00 |
| product | 3.0 | 5.0 | 4.0 | 1.00 |
| price | 3.0 | 5.0 | 4.0 | 1.00 |
| detail | 1.2 | 2.2 | 1.6 | 1.15 |
| montage | 1.0 | 1.8 | 1.3 | 1.25 |
| buy | 2.4 | 3.6 | 3.0 | 1.00 |
| end | 4.0 | 5.0 | 4.6 | 1.00 |

The planner starts every scene at its ideal, then balances the total towards 22.6s (override
with `--target-seconds`) by moving scenes inside their own bounds, cheapest first. Two rules
are absolute: the total stays between 20 and 30s, and the first scene ends inside the first
2 seconds so the hook is on screen before a viewer can swipe. A short take is never stretched
to length: if the source runs out, the run calls `capture_site.py` again and fails loudly
rather than holding a frozen frame.

## Beat detection, the actual audio

`beat_sync.detect()` decodes the chosen bed with librosa (ffmpeg underneath) and returns the
tempo, the beat times in seconds, a confidence and a method. A track only counts as having a
pulse when the inter-beat spread is tight (CV under 0.30), there are at least 12 beats, and
onset energy at the beats is at least 0.18 of the track's own energy. Rubato piano and free
ambient fail that test on purpose.

Then `plan()` walks the timeline scene by scene and snaps each cut to the nearest detected
beat, as long as that beat is inside the scene's role bounds and within twice the tolerance
(0.30s). A cut that cannot reach a beat keeps its intended length and is logged as off-beat.
The run log records bpm, method, the first 64 beat times, every cut with its wanted time, the
beat it landed on and how far it moved in milliseconds, plus how many cuts landed on a beat.

When a track has no dependable pulse the planner falls back to a fixed 120 BPM grid, says so
in the log under `beats.ok = false` and `beats.fallback_reason`, and the video still renders.
It never pretends a beat was found.

## Transition mapping, chosen by what the cut is doing

One transition per cut. The mapping is deterministic and in this order, not random:

1. `end` scene: static hold in, no movement, no zoom. The end card is the only clean landing.
2. explicit `transition` in the brief: used as written, for when a specific cut needs a call.
3. montage or detail role, or a segment marked `"motion": true`, landing on a weak beat:
   `slideleft` or `slideright` at 0.14s, alternating direction on each whip so the eye is
   not dragged the same way twice. Movement follows movement.
4. strong beat (top third of the track's onset strengths), or any hook or price cut: hard cut,
   no fade, `0.00s`.
5. the cut immediately before the end card: `fade` at 0.40s. This is the one deliberate
   breath in the piece, the moment the viewer stops being pushed and reads the URL.
6. anything else: hard cut.

Counting: the crossfade overlap (0.40s) is subtracted from the total for every fade, so the
total the log reports is the real length of the file.

## Step 3, job JSON

```json
{
  "mode": "buyer",
  "product": {"name": "Tecno Camon 30", "price_kes": 24500,
              "url": "https://malihubke.online/products/seed-tecno-camon-30"},
  "brand_color": "#D68A52",
  "background_color": "#101014",
  "target_seconds": 22.6,
  "sources": ["output/<run>/<slug>/raw.mp4"],
  "segments": [
    {"role": "hook", "source": 0, "in": 1.6, "out": 3.8, "motion": false,
     "overlays": [{"kicker": "Phones", "headline": "This phone is already listed", "start": 0, "end": 1.4}]},
    {"role": "hook", "source": 0, "in": 3.9, "out": 6.0,
     "overlays": [{"kicker": "", "headline": "KES 24,500", "start": 0, "end": 1.4}]},
    {"role": "product", "source": 0, "in": 6.2, "out": 10.4,
     "overlays": [{"kicker": "Phones", "headline": "Tecno Camon 30", "sub": "Verified seller, Nairobi"}]},
    {"role": "price", "source": 0, "in": 10.5, "out": 14.9,
     "overlays": [{"kicker": "", "headline": "Brand new, sealed", "price": 24500, "sub": ""}]},
    {"role": "detail", "source": 0, "in": 15.0, "out": 16.8, "motion": true,
     "overlays": [{"kicker": "Specs", "headline": "50MP selfie camera"}]},
    {"role": "montage", "source": 0, "in": 17.0, "out": 18.6, "motion": true},
    {"role": "buy", "source": 0, "in": 19.0, "out": 22.4,
     "overlays": [{"kicker": "How it works", "headline": "Tap the listing, pay with M-Pesa", "sub": "Checkout on Paystack"}]},
    {"role": "end", "end": true,
     "overlays": [{"kicker": "", "headline": "Buy on MaliHub", "sub": "Verified sellers across Kenya", "price": 24500}]}
  ],
  "hooks": ["Your next phone", "This phone is already listed", "KES 24,500"],
  "music": null
}
```

- `role` decides the length and the transition. Without a role the planner assumes hook for
  the first scene, product, price, buy, end for the rest in order, so always write it.
- `in` and `out` are where the scene starts in the source and the shape you want. The planner
  moves them to land the cut on a beat and to fit the role's bounds, and starts the scene at a
  different point in the source if the take is long enough (`--manual-timing` keeps them exact).
- `motion: true` marks a segment where the footage moves (a scroll, a pan), so a beat that is
  not strong gets a whip instead of a hard cut.
- `overlays` are fitted to the planned length: one plate per scene spreads over the whole
  scene, several share it, and a plate is never left hanging past the cut.
- `price` inside a scene overrides the product price, `"price": null` hides the pill.
- The last segment always renders as the end card and always shows the URL.
- The brief's own durations are a starting point only. The planner owns the total.

## Step 4, the copy

Everything from the listing facts only, short sentences, Kenyan shopper register.

- facebook.txt: 2 to 4 lines, product name, price in KES, the one benefit, who it is for, the
  exact listing URL, the call to action, 3 to 5 hashtags. About 200 to 400 characters.
- x.txt: 280 characters hard max including URL and hashtags. One price, one benefit, the link,
  2 hashtags max. Aim 200.
- instagram.txt: hook first line, two or three short lines of value, plain call to action to
  the listing, then one block of 8 to 12 hashtags mixing category, city and brand.
- tiktok.txt: first line is the hook, under 60 characters, then two or three very short
  spoken-style lines, then buy on malihubke.online, then 4 to 6 hashtags. Under 300 characters.

Hashtags to draw from, never all of them: #MaliHubKenya #MaliHub #Kenya #Nairobi #Mombasa
#ShopKenya #KenyaOnlineShopping #Mpesa #FurnitureKenya #PhonesKenya #FashionKenya
#HomeAppliances #ElectronicsKenya #VerifiedSellers

Never promise delivery times, discounts or stock. Never mention a competitor or a WhatsApp number.

## Step 5, render

```
# 1. real footage of the live listing, 9:16, at phone size
python3 malihub-skill/capture_site.py \
  --url https://malihubke.online/products/<slug> \
  --out output/malihub-video-YYYY-MM-DD/<slug>/raw.mp4 \
  --hold-top 3.2 --scroll 20 --hold-bottom 3.2 --min-secs 24

# 2. see the plan before spending a render: cuts, durations, transitions, BPM
python3 malihub-skill/edit_video.py output/malihub-video-YYYY-MM-DD/<slug>/brief.json --plan-only

# 3. render
python3 malihub-skill/edit_video.py output/malihub-video-YYYY-MM-DD/<slug>/brief.json \
  --out-dir output/malihub-video-YYYY-MM-DD/<slug>
```

A render takes 40 to 120 seconds with beat detection. `--plan-only` is free and fast (it still
decodes the bed) and is the right way to check pacing before encoding. `--manual-timing` keeps
the brief's own in/out and skips beat sync, and the log records that choice. `--captions-only`
rewrites copy without re-encoding.

## Step 6, validate

```
python3 <workspace>/motionbrag/scripts/validate_video.py output/.../video.mp4
```

Needs 1080x1920 and 20 to 30 seconds. Then pull one frame per scene (`ffmpeg -ss <t> -i
video.mp4 -frames:v 1 frame.png`) and look at them: no clipped text, price readable, URL
plate fully inside the frame, nothing important in the bottom 300px or top 200px. Shorten a
headline and re-render rather than shrinking type.

## Step 7, deliver

Report the folder, the video as MEDIA:<absolute path>, and the four captions in the message.
Say plainly these are files only: Facebook posting needs the owner's yes per post, and
Instagram, X and TikTok are manual uploads.

## Output layout

```
output/malihub-video-YYYY-MM-DD/<product-slug>/
  video.mp4  facebook.txt  x.txt  instagram.txt  tiktok.txt  brief.json
```

## How to run it

One listing, by asking in chat:

  make a malihub video for https://malihubke.online/listings/<slug>

One listing, by hand:

```
cd <workspace>
mkdir -p output/malihub-video-2026-12-04/tecno-camon-30
# write brief.json into that folder first
python3 malihub-skill/malihub_video.py output/malihub-video-2026-12-04/tecno-camon-30/brief.json \
  --out-dir output/malihub-video-2026-12-04/tecno-camon-30
```

Three listings in a batch, one dated folder, three product subfolders, three briefs:

```
cd <workspace>
for d in tecno-camon-30 3-seater-fabric-sofa ankara-wrap-dress; do
  python3 malihub-skill/malihub_video.py "output/malihub-video-2026-12-04/$d/brief.json" \
    --out-dir "output/malihub-video-2026-12-04/$d"
done
```

In chat: make malihub videos for these three listings, then the URLs or names.

## Reuse note

MotionBrag (slug wtc6hwshe7m) owns the promo video system: same ffmpeg and Pillow stack, same
scene thinking, same validate_video.py gate. This skill adds the MaliHub layer only: listing
photos, price pills, platform safe margins, the URL end card and the per-platform copy. If
MotionBrag gains a capability, read its playbook and use it here instead of adding a renderer.

## Music library and --mood

Every bed comes from malihub-skill/music, declared in music/LIBRARY.json. Nothing is played that the manifest does not vouch for: music_lib.choose() refuses an unknown file and music/verify_library.py fails on a stray mp3, a missing file, a non CC0/CC BY/CC BY-SA licence or a file that will not decode.

Run the audit any time (it also greps the scripts, the briefs and the output folders for a track with no manifest entry):

    python3 malihub-skill/music/verify_library.py

Moods: upbeat (buyer default, bright and energetic), calm (premium and slow, good for a price or a big-ticket item), afro (seller default, afro and urban feel), punchy (short percussive hits, good for a hook-led cut).

Selection order: --mood, then a mood named in the brief, then the mode default (buyer -> upbeat, seller -> afro), then the library fallback (upbeat). An unknown mood or an unknown track never crashes the run, it falls back and the run log records mood_requested and source_of_choice. Free text is matched loosely, so "afrobeat" or "Chill" land on the right folder.

    python3 malihub-skill/edit_video.py <brief.json> --out-dir <dir> --mood calm
    python3 malihub-skill/malihub_video.py <brief.json> --out-dir <dir> --mood punchy

Ducking, the music fade in and out, and the 20 to 30 second trim are unchanged: the bed is sidechain-compressed under any voice track and trimmed to the cut.

## Hook variants and --hook

A brief holds up to three hooks. The first is used unless you pick another, and an out of range index stops the run instead of silently using the first.

    "hooks": ["55 inches of 4K", "61,999 for a 55 inch", "Upgrade movie night"]

    python3 malihub-skill/edit_video.py <brief.json> --out-dir <dir> --hook 2

## Safe margin check

Every overlay element is measured as it is drawn (headline, sub, kicker, price pill, plate) and checked against the platform safe box, 72 px sides, 200 px top, 300 px bottom. A box that crosses the line by 6 px or less (a stroke edge) is nudged back inside. Anything bigger fails the whole render with the offending element named, before a single frame is encoded. Nothing is checked by eye any more.

## Capture robustness

capture_site.py refuses to hand back footage that cannot make the cut. If the take is under 24 s it automatically relogs a second take that scrolls slower (lower steps per second), longer, and deeper (1.4x the scroll distance), then picks the longer one. It does not duplicate or freeze frames to reach a length. If the second take is still too short, it fails loudly.

## End card links

The plate carries the short readable form (scheme stripped), and the exact full URL stays in every caption file plus links.txt. The target is fetched before it is printed: a non 200 or a redirect to a missing page stops the run and reports the status. --no-link-check exists only for offline renders.

## Thumbnail

A cover frame is written to thumbnail.jpg by default. Ten frames across the first three quarters of the cut are sampled and the sharpest (highest edge detail) is kept, so the cover is a real frame from the body of the video, never the flat end card.

    python3 malihub-skill/edit_video.py <brief.json> --out-dir <dir> --thumbnail cover.jpg
    python3 malihub-skill/edit_video.py <brief.json> --out-dir <dir> --no-thumbnail

## Run log

Each output folder gets run_log.json: listing name, URL and price, mode, duration, resolution, segment count, hook used, the music track with its author and licence, the safe margin result, thumbnail frame time, the end card link check and the full validator output.

It also carries the edit itself:

- `beat_sync`: method, detected `bpm`, confidence, the beat times in seconds, every cut with its wanted time, the beat it landed on, `snap_ms` and `beat_strength`, plus `cuts_total`, `cuts_on_beat`, `cuts_within_120ms`, `offbeat_cuts`, `mean_snap_ms`, `max_snap_ms` and the `transitions_used` tally. When the track has no pulse it says so: `beats.ok: false` with `beats.fallback_reason` and the 120 BPM grid it used instead.
- `edit.scene_lengths`: the real length of each scene as encoded, `edit.roles`, `edit.transitions`, `edit.pacing_spread` (longest minus shortest scene), and `edit.hook_within_seconds`.

Read `beat_sync.cuts_on_beat` against `beat_sync.cuts_total` before shipping. Anything under half means the bed and the edit are fighting and the mood is probably wrong for the material.

## Example commands

Buyer, default mood and first hook:

    python3 malihub-skill/capture_site.py --plan output/<run>/<slug>/plan.json --out output/<run>/<slug>/capture/raw.mp4
    python3 malihub-skill/edit_video.py output/<run>/<slug>/brief.json --out-dir output/<run>/<slug>

Seller with an afro bed and the second hook, plus a custom cover name:

    python3 malihub-skill/edit_video.py output/<run>/seller-recruit/brief.json --out-dir output/<run>/seller-recruit --mood afro --hook 2 --thumbnail cover.jpg

Mood override on a premium listing:

    python3 malihub-skill/edit_video.py output/<run>/<slug>/brief.json --out-dir output/<run>/<slug> --mood calm

Never post. Everything above writes files only.
