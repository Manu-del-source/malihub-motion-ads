# Cross-brand editing research library

Use these case-study descriptions as inspiration, not copied visuals or sound. These sources were researched from public project pages; do not claim frame-by-frame or audio inspection. Add future references with URL, what was actually observed, reusable technique, and limitations. Keep this ledger cumulative.

| Reference | Transferable technique | Use |
|---|---|---|
| [Ordinary Folk: Google Gemini](https://www.ordinaryfolk.co/project/gemini) | Meaningful animated text supporting real product capabilities; bold graphic hierarchy | Software and app launch, kinetic type |
| [Ordinary Folk: Solimar](https://www.ordinaryfolk.co/project/the-trade-desk-solimar) | A cohesive visual motif across UI film, trailer, loops and event screens | Multi-format campaign systems |
| [Ordinary Folk process](https://www.ordinaryfolk.co/process) | Message → design → animation, with audio considered throughout | All projects |
| [BUCK: Thorne](https://buck.co/work/thorne) | Tactile visual system, warm colors and macro/micro transitions | Premium brand film, physical products |
| [BUCK: Portal](https://buck.co/work/facebook-aka-portal) | 3D narrative scenes grounded in everyday product use | Lifestyle and character-driven ads |
| [BUCK: Headspace Members](https://www.buck.co/work/headspace-members) | Live action with animated graphical overlays supporting real human stories | Testimonials, documentary-style promotions |
| [ManvsMachine: Affinity relaunch](https://www.stashmedia.tv/zero-bucks-given-manvsmachine-keeps-it-kinetic-for-canva/) | Fast-paced combination of software demo, kinetic typography, 2D and 3D illustration | High-energy creative tools, launch trailers |
| [Adobe: J and L cuts](https://helpx.adobe.com/premiere/desktop/edit-projects/trim-clips/perform-j-cuts-and-l-cuts.html) | Let incoming sound lead the picture or outgoing sound overlap the next shot | Interviews, narrative footage |
| [Adobe: match cuts](https://www.adobe.com/creativecloud/video/post-production/cuts-in-film/match-cut.html) | Match composition, action or sound across different shots | Fluid editorial transitions |

## Brand-neutral workflow
Obtain the brand name, logo, palette, typeface if licensed, audience, intended platform, desired tone, assets, facts, CTA, destination URL, voice permission and music rights. Use the actual client's facts and requested language. Never assume MaliHub, Kenya, KES, marketplace language, or orange branding for another project. Do not force a product-listing template onto a service brand.

For generic brand campaigns use campaign_film.py with the `brand` object:
```json
{
  "brand": {
    "name": "Example Studio",
    "header": "EXAMPLE STUDIO",
    "url": "example.com",
    "cta": "Explore our collection",
    "accent": "#6854d8",
    "dark": "#19152c",
    "light": "#f5f1ff",
    "card_label": "Explore"
  },
  "style": "catalog",
  "products": [
    {"name": "Item A", "photo": "assets/a.png"},
    {"name": "Item B", "photo": "assets/b.png"}
  ],
  "headlines": ["Discover more.", "Explore the details.", "Find your favourite."],
  "audio": {"preset": "house"}
}
```
Provide custom logo at root and use `story` or `rhythm_headlines` for corresponding styles. Omit URL if unknown. Without brand object, existing MaliHub defaults remain for compatibility; always include brand object for other clients. For services use real screenshots or service photographs as item cards only when that presentation suits the brief; otherwise use timeline_editor and custom scene animation. For a voice-first video use voice_first.py with verified phrases and scenes. Studio and monitor renderers remain MaliHub listing-specific; do not use them unchanged for other businesses.

## Technique recipes (design guidance, not claims of bundled automation)
- **UI/product demo:** capture true interface; isolate a meaningful interaction; zoom only enough to read it; use cursor emphasis, screen masks, contextual title, end on result.
- **Kinetic type:** establish grid and type scale; reveal words on stressed syllables or percussion; animate one dominant property per beat; keep words readable long enough.
- **Premium product:** photograph actual details; combine macro and wide; use a restrained optical-style move, light/shadow separation, subtle texture; match cut by shape or action.
- **Documentary/testimonial:** preserve real speaker, dialogue continuity and room tone; use J/L cuts, B-roll anchored to actual statement, restrained lower thirds.
- **Social performance ad:** hook early, show authentic demonstration, credible benefit, CTA, test alternate hooks rather than making unverified promises.
- **Short narrative:** storyboard setup/change/payoff; use a consistent color and motion system, silence for emphasis, intentional sound bridges.
- **Sound design:** maintain independent dialogue/music/effects tracks; use impact for accents, swishes for moving transitions, tactile foley for real actions, atmosphere for location. Do not use one generic soundtrack for every film.
- **Advanced techniques:** true 3D, tracking, masking, rotoscoping, compositing and sophisticated keyframes require verified suitable tools; do not present descriptive recipes as implemented renderer features.
