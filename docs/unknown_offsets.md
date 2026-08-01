# Unknown offsets / active hypotheses

Track open questions here. Prefer linking to annotation JSON exports.

| Offset | Hypothesis | Why | Status |
|---|---|---|---|
| real `.ROS` `0x00` | Magic / signature | Synthetic uses `ROS\x00`; real files TBD | unverified |
| real header+4 | Version dword | Common pattern; needs real samples | unverified |
| real repeated 64-byte stride | Possible player records | Detector ranks this on many binaries; **not** confirmed as game players | unverified |

Synthetic fixture offsets are **confirmed** under profile `synthetic_v1` —
see `docs/known_offsets.md`.

Update this file whenever bookmarks / field guesses stabilize for real rosters.
