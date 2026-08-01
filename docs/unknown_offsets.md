# Unknown offsets / active hypotheses

Track open questions here. Prefer linking to annotation JSON exports.

| Offset | Hypothesis | Why | Status |
|---|---|---|---|
| `0x00` | Magic / signature | Synthetic fixtures use `ROS\\x00`; real files TBD | unverified |
| header+4 | Version dword | Common pattern; needs real samples | unverified |
| repeated 64-byte stride | Possible player records | Structure detector often ranks this highly on synthetic data | unverified |

Update this file whenever bookmarks / field guesses stabilize.
