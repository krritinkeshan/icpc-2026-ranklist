#!/usr/bin/env python3
"""Build amritapuri.html: the released Amritapuri team list, sorted by overall standing.

Inputs, all next to this script:
  index.html      overall page, used as the template
  pool.json       overall standings for all teams
  amritapuri.csv  list released at https://amritaicpc.in/selected-amritapuri

Team name, institute and site come from the Amritapuri list. Everything else comes
from the overall list. Stops with an error if a team or expected markup is missing.
"""
import csv
import html
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGE_SIZE = 100
NAV_OVERALL = '<a href="index.html" aria-current="page">Overall</a><a href="amritapuri.html">Amritapuri</a>'
NAV_AMRITA = '<a href="index.html">Overall</a><a href="amritapuri.html" aria-current="page">Amritapuri</a>'
OLD_COLUMN_CSS = (
    'td:first-child,td:nth-child(n+5){text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}'
    'td:nth-child(2){white-space:nowrap;font-family:monospace}'
    'td:nth-child(3){font-weight:bold;min-width:200px;max-width:300px;overflow-wrap:anywhere}'
    'td:nth-child(4){min-width:260px;max-width:360px;overflow-wrap:anywhere}'
)
NEW_COLUMN_CSS = (
    'td:first-child,td:nth-child(2),td:nth-child(n+6){text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}'
    'td:nth-child(3){white-space:nowrap;font-family:monospace}'
    'td:nth-child(4){font-weight:bold;min-width:200px;max-width:300px;overflow-wrap:anywhere}'
    'td:nth-child(5){min-width:260px;max-width:360px;overflow-wrap:anywhere}'
)
EXTRA_CSS = (
    '.tag{display:inline-block;margin-left:6px;padding:0 8px;border-radius:999px;background:#e3edf7;'
    'color:var(--navy);font-size:12px;white-space:nowrap}'
    'tbody tr.tentative,tbody tr.tentative:hover{background:#fff4d6}'
    '.tentative .tag{background:#fde9b0;color:#6b4e00}\n'
)


def swap(text, old, new):
    found = text.count(old)
    if found != 1:
        raise SystemExit(f'Expected exactly one {old!r} in index.html, found {found}')
    return text.replace(old, new)


def swap_block(text, pattern, new):
    text, found = re.subn(pattern, lambda _: new, text, flags=re.S)
    if found != 1:
        raise SystemExit(f'Expected exactly one match for {pattern!r}, found {found}')
    return text


def cell(value):
    return f'<td>{html.escape(value, quote=False)}</td>'


def load_teams(pool):
    position = {row[1]: index for index, row in enumerate(pool)}
    with open(ROOT / 'amritapuri.csv', encoding='utf-8-sig', newline='') as file:
        teams = list(csv.DictReader(file))
    usernames = [team['Username'].strip() for team in teams]
    missing = [name for name in usernames if name not in position]
    if missing:
        raise SystemExit(f'{len(missing)} teams are not in the overall list: {missing}')
    if len(set(usernames)) != len(usernames):
        raise SystemExit('amritapuri.csv has duplicate usernames')
    return sorted(((position[team['Username'].strip()], team) for team in teams), key=lambda item: item[0])


def table_row(amrita_standing, overall, team):
    tentative = team['Tentative'].strip() == 'true'
    name = html.escape(team['Team Name'], quote=False)
    if team['WomenOnly'].strip() == 'true':
        name += ' <span class="tag">Women Only Slot</span>'
    if tentative:
        name += ' <span class="tag">Tentative</span>'
    cells = [
        cell(overall[0]),
        cell(str(amrita_standing)),
        cell(overall[1]),
        f'<td>{name}</td>',
        cell(team['Institution']),
        cell(team['Site']),
        *map(cell, overall[4:]),
    ]
    row_class = ' class="tentative"' if tentative else ''
    return f'<tr{row_class}>' + ''.join(cells) + '</tr>'


def main():
    pool = json.loads((ROOT / 'pool.json').read_text(encoding='utf-8'))['rows']
    teams = load_teams(pool)
    rows = [table_row(rank, pool[index], team) for rank, (index, team) in enumerate(teams, 1)]
    pages = math.ceil(len(rows) / PAGE_SIZE)
    options = ''.join(f'<option value="{n}">{n}</option>' for n in range(1, pages + 1))

    page = (ROOT / 'index.html').read_text(encoding='utf-8')
    page = swap(page, '<!-- saved from url=(0045)https://indiaicpc.in/selection_pool_2026.html -->\n', '')
    page = swap(page, 'content="Unofficial copy of the final regional selection pool for the ICPC India Preliminary Contest 2026."',
                'content="Unofficial list of teams selected for the ICPC Amritapuri Onsite Round 2026, sorted by overall standing."')
    page = swap(page, '<title>Final Regional Selection Pool | Unofficial copy</title>',
                '<title>Amritapuri Selected Teams | Unofficial copy</title>')
    page = swap(page, OLD_COLUMN_CSS, NEW_COLUMN_CSS)
    page = swap(page, '</style>', EXTRA_CSS + '</style>')
    page = swap(page, '<a href="https://indiaicpc.in/selection_pool_2026.html">Unofficial copy. See the official list</a><p class="eyebrow">ICPC INDIA PRELIMINARY CONTEST 2026</p>',
                '<a href="https://amritaicpc.in/selected-amritapuri">Unofficial copy. See the official list</a><p class="eyebrow">ICPC AMRITAPURI ONSITE ROUND 2026</p>')
    page = swap(page, '<h1>Final Regional Selection Pool</h1>',
                f'<h1>Selected Teams</h1>\n<p>{len(rows)} teams, sorted by overall standing</p>')
    page = swap(page, NAV_OVERALL, NAV_AMRITA)
    page = swap(page, 'placeholder="Team name, institute or preliminary username"',
                'placeholder="Team name, institute, site or preliminary username"')
    page = swap(page, 'aria-label="Selection pool pages"', 'aria-label="Amritapuri list pages"')
    page = swap(page, 'aria-label="Selection pool pages below table"', 'aria-label="Amritapuri list pages below table"')
    page = swap_block(page, r'(?<=<select id="page" aria-label="Select page">).*?(?=</select>)', options)
    page = swap(page, '<span id="page-total">of 39</span>', f'<span id="page-total">of {pages}</span>')
    page = swap(page, 'Page 1 of 39', f'Page 1 of {pages}')
    page = swap(page, 'Showing teams 1–100 of 3,884. 100 teams per page.',
                f'Showing teams 1–{min(PAGE_SIZE, len(rows))} of {len(rows)}. 100 teams per page.')
    page = swap(page, 'aria-label="Final regional selection pool"', 'aria-label="Amritapuri selected teams"')
    page = swap(page, '<caption>ICPC India Preliminary Contest 2026 — Final Regional Selection Pool</caption>',
                '<caption>ICPC Amritapuri Onsite Round 2026 — Selected Teams by Overall Standing</caption>')
    page = swap(page, '<th scope="col">Standing</th>', '<th scope="col">Standing</th><th scope="col">Amrita Standing</th>')
    page = swap(page, '<th scope="col">Institute Name(s)</th>', '<th scope="col">Institute Name(s)</th><th scope="col">Site</th>')
    page = swap_block(page, r'(?<=<tbody id="results">).*?(?=</tbody>)', '\n' + ''.join(rows))
    page = swap_block(page, r'<footer>.*?</footer>',
                      '<footer><p>Unofficial copy saved on 4 November 2026. Not run by ICPC or its organisers. '
                      'Team list from <a href="https://amritaicpc.in/selected-amritapuri">amritaicpc.in</a>. '
                      'Standings from the <a href="index.html">overall selection pool</a>. '
                      'Amrita Standing is calculated here and is not an official rank.</p></footer>')
    # Amrita Standing and Site add columns, so search reads username, team, institute and site.
    page = swap(page, '[1,2,3].map', '[2,3,4,5].map')

    (ROOT / 'amritapuri.html').write_text(page, encoding='utf-8')
    print(f'Wrote amritapuri.html: {len(rows)} teams, {pages} pages')


if __name__ == '__main__':
    main()
