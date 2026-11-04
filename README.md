# ICPC India 2026 ranklist

Unofficial copy of the ICPC India 2026 selection pool, plus the teams selected for the Amritapuri, Mathura, Chennai and Kanpur regionals, sorted by overall standing. Not run by ICPC or its organisers.

**Live site:** https://krritinkeshan.github.io/icpc-2026-ranklist/

| Page | Selected | Waiting list | Source |
|---|---|---|---|
| `index.html` | 3,884 in the pool | | https://indiaicpc.in/selection_pool_2026.html |
| `amritapuri.html` | 364 | | https://amritaicpc.in/selected-amritapuri |
| `mathura.html` | 100 | 12 | https://mathuraicpc.in/ranklist |
| `chennai.html` | 120 | 59 | https://icpcchennai.vercel.app/contest-info/official-ranklist |
| `kanpur.html` | 240 | 25 | https://kanpur.indiaicpc.in/onsite2026.html |

Data was saved on 4 November 2026. Regional standings are calculated here and are not official ranks. Teams tied overall share a regional standing. Chennai's site still marks its list as tentative.

Mathura and Kanpur publish team IDs, not preliminary usernames, so `Username` in `mathura.csv` and `kanpur.csv` was matched from team name and institute. The `Matched By` column shows how each team was linked.

To rebuild the regional pages after updating a CSV:

```
python3 build_regionals.py
```
