# Lantern — visual direction (R4-01, proposal awaiting team approval)

Working name; trademark not checked. A calm light that listens, not a clinician,
person or ambulance service. No medical emblems.

| Token          | Hex                   | Meaning                         |
| -------------- | --------------------- | ------------------------------- |
| navy / surface | `#0b1430` / `#16214a` | background                      |
| ink / muted    | `#f5f7ff` / `#bcc6e4` | text                            |
| teal           | `#2dd4bf`             | primary action                  |
| amber          | `#fbbf24`             | not confirmed / needs attention |
| green          | `#4ade80`             | saved only                      |
| red            | `#c4262e`             | Stop only                       |
| lavender       | `#b8a6ff`             | mascot and focus ring           |

Colour is never the only signal: every state also has words.
Type: Noto Sans, with SC, Tamil and Bengali. Main controls are at least 56 px tall.

## Mascot (R4-03)

Personality: an attentive concierge. `Face.tsx` draws eyes and a mouth that
follow the app state; it stays a glowing orb, not a person or clinician.

`components/mascot/Mascot.tsx` takes `state` only. The source is the shader code
in `Orb.tsx` (original, no external art). Libraries: three.js and React Three
Fiber (MIT). A static 2D orb is used for reduced motion, under 4 GB memory or 4
cores, no WebGL2, or a render error. Preview every state at `/mascot`.
