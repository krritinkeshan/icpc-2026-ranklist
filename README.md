# ICPC India 2026 ranklist

Unofficial copy of the ICPC India 2026 selection pool, the teams at the Amritapuri, Chennai, Kanpur and Mathura regionals, and the final ranklists of the regionals held so far. Not run by ICPC or its organisers.

**Live site:** https://krritinkeshan.github.io/icpc-2026-ranklist/

| Page | Teams | Source |
|---|---|---|
| `index.html` | 3,883 in the pool | https://indiaicpc.in/selection_pool_2026.html |
| `amritapuri.html` | 385 selected | https://amritaicpc.in/selected-amritapuri |
| `chennai.html`, `chennai-ranklist.html` | 115 took part | https://icpcchennai.vercel.app/final-ranklist |
| `kanpur.html`, `kanpur-ranklist.html` | 231 took part | https://kanpur.indiaicpc.in/ranklist_2026.html |
| `mathura.html`, `mathura-ranklist.html` | 99 took part | https://mathuraicpc.in/ranklist |

Data was saved on 31 December 2026. Amritapuri is on 1–2 January 2027, so its page lists the selected teams. The other regional pages list the teams in the official final ranklist, so selected teams that are missing from it are left out.

## Marks on the ranklists

These are added here and are not official.

- **Light red:** another team from the same college topped a regional, so this team is out of the race for the Asia West Finals. The rule is on https://wc.indiaicpc.in/: "Other teams of the Champion Institutes (i.e., an institute that has at least one Champion Team) are not eligible to participate in AWC."
- **Yellow:** the team did better at another regional it already played: more problems solved, or the same number and a better rank.
- **(In Amritapuri):** the team is still to play at Amritapuri.

## Data

- `chennai.csv`, `kanpur.csv` and `mathura.csv` hold the final ranklists. These sites do not publish preliminary usernames with their results, so each team was linked to its `Username` through the site's selection list. `Matched By` shows how.
- `members.csv` holds team members, with a Codeforces ID where one is confirmed. Names come from ICPC's public Kanpur team page, the Mathura participant list, and members' own Codeforces profiles or team posts. `Found By` shows how each ID was found. An ID is listed only when two things agree, such as name and college.
- A "seed" on a regional page is a team's order by preliminary standing. It is calculated here.

To rebuild every page after changing a CSV, `pool.json` or `template.html`:

```
python3 build_regionals.py
```
