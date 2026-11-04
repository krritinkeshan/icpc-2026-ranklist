#!/usr/bin/env python3
"""Build the regional pages: each site's released teams, sorted by overall standing.

Inputs, all next to this script:
  index.html   overall page, used as the template
  pool.json    overall standings for all teams
  <site>.csv   team list released by each site in SITES

Team name, institute and the site's own column come from the site's list. Everything
else comes from the overall list. Stops with an error if a team or expected markup is missing.
"""
import csv
import html
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
PAGE_SIZE = 100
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
    '.tentative .tag{background:#fde9b0;color:#6b4e00}'
    'tbody tr.waiting,tbody tr.waiting:hover{background:#e8eef5}'
    '.waiting .tag{background:#d3deeb}\n'
)
MATCH_NOTE = 'lists team IDs, not preliminary usernames, so teams are matched to the overall list by team name and institute.'


@dataclass(frozen=True)
class Site:
    slug: str         # page and CSV name
    label: str        # button text
    event: str
    source: str       # official list
    standing: str     # heading of the regional standing column
    column: str       # heading of the column taken from the site's list
    field: str        # CSV field shown in that column
    notice: str = ''  # extra line in the page header
    note: str = ''    # extra sentence in the footer


SITES = (
    Site('amritapuri', 'Amritapuri', 'ICPC Amritapuri Onsite Round 2026',
         'https://amritaicpc.in/selected-amritapuri', 'Amrita Standing', 'Site', 'Site'),
    Site('mathura', 'Mathura', 'ICPC Mathura Regional 2026',
         'https://mathuraicpc.in/ranklist', 'Mathura Standing', 'Selection Quota', 'Category',
         note=f'Mathura {MATCH_NOTE}'),
    Site('chennai', 'Chennai', 'ICPC Chennai Region 2026',
         'https://icpcchennai.vercel.app/contest-info/official-ranklist', 'Chennai Standing', 'Category', 'Category',
         notice="Chennai's site still marks this list as tentative.",
         note='Chennai shows its waitlist by institute, so the WL numbers here follow overall standing.'),
    Site('kanpur', 'Kanpur', 'ICPC Kanpur Regional 2026',
         'https://kanpur.indiaicpc.in/onsite2026.html', 'Kanpur Standing', 'Selection Quota', 'Category',
         note=f'Kanpur {MATCH_NOTE}'),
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


def nav_links(current):
    links = [('index.html', 'Overall'), *((f'{site.slug}.html', site.label) for site in SITES)]
    marker = ' aria-current="page"'
    return ''.join(f'<a href="{href}"{marker if href == current else ""}>{label}</a>' for href, label in links)


def waiting_number(team):
    return team.get('Waiting', '').strip()


def load_teams(site, pool):
    position = {row[1]: index for index, row in enumerate(pool)}
    with open(ROOT / f'{site.slug}.csv', encoding='utf-8-sig', newline='') as file:
        teams = list(csv.DictReader(file))
    usernames = [team['Username'].strip() for team in teams]
    missing = [name for name in usernames if name not in position]
    if missing:
        raise SystemExit(f'{len(missing)} {site.label} teams are not in the overall list: {missing}')
    if len(set(usernames)) != len(usernames):
        raise SystemExit(f'{site.slug}.csv has duplicate usernames')
    # Selected teams first, then the waiting list, each by overall standing.
    return sorted(((position[team['Username'].strip()], team) for team in teams),
                  key=lambda item: (bool(waiting_number(item[1])), item[0]))


def standing_labels(teams, pool):
    """Number selected teams from 1. Teams tied overall share a number, as they do in the overall list."""
    labels, previous = [], None
    for number, (index, team) in enumerate(teams, 1):
        if waiting_number(team):
            labels.append(f'WL {waiting_number(team)}')
            continue
        labels.append(labels[-1] if pool[index][0] == previous else str(number))
        previous = pool[index][0]
    return labels


def table_row(site, standing, overall, team):
    tentative = team['Tentative'].strip() == 'true'
    waiting = waiting_number(team)
    name = html.escape(team['Team Name'], quote=False)
    if team.get('WomenOnly', '').strip() == 'true':
        name += ' <span class="tag">Women Only Slot</span>'
    if tentative:
        name += ' <span class="tag">Tentative</span>'
    if waiting:
        name += ' <span class="tag">Waiting List</span>'
    cells = [
        cell(overall[0]),
        cell(standing),
        cell(overall[1]),
        f'<td>{name}</td>',
        cell(team['Institution']),
        cell(team[site.field]),
        *map(cell, overall[4:]),
    ]
    row_class = ' class="tentative"' if tentative else ' class="waiting"' if waiting else ''
    return f'<tr{row_class}>' + ''.join(cells) + '</tr>'


def build_page(site, template, pool):
    teams = load_teams(site, pool)
    labels = standing_labels(teams, pool)
    rows = [table_row(site, label, pool[index], team) for label, (index, team) in zip(labels, teams)]
    on_waiting_list = sum(bool(waiting_number(team)) for _, team in teams)
    selected = len(rows) - on_waiting_list
    pages = math.ceil(len(rows) / PAGE_SIZE)
    options = ''.join(f'<option value="{n}">{n}</option>' for n in range(1, pages + 1))
    summary = f'{selected} teams, sorted by overall standing'
    if on_waiting_list:
        summary += f', then {on_waiting_list} on the waiting list'
    notice = f'\n<p>{site.notice}</p>' if site.notice else ''
    note = f' {site.note}' if site.note else ''
    host = urlsplit(site.source).hostname

    page = swap(template, '<!-- saved from url=(0045)https://indiaicpc.in/selection_pool_2026.html -->\n', '')
    page = swap(page, 'content="Unofficial copy of the final regional selection pool for the ICPC India Preliminary Contest 2026."',
                f'content="Unofficial list of teams selected for the {site.event}, sorted by overall standing."')
    page = swap(page, '<title>Final Regional Selection Pool | Unofficial copy</title>',
                f'<title>{site.label} Selected Teams | Unofficial copy</title>')
    page = swap(page, OLD_COLUMN_CSS, NEW_COLUMN_CSS)
    page = swap(page, '</style>', EXTRA_CSS + '</style>')
    page = swap(page, '<a href="https://indiaicpc.in/selection_pool_2026.html">Unofficial copy. See the official list</a><p class="eyebrow">ICPC INDIA PRELIMINARY CONTEST 2026</p>',
                f'<a href="{site.source}">Unofficial copy. See the official list</a><p class="eyebrow">{site.event.upper()}</p>')
    page = swap(page, '<h1>Final Regional Selection Pool</h1>', f'<h1>Selected Teams</h1>\n<p>{summary}</p>{notice}')
    page = swap(page, nav_links('index.html'), nav_links(f'{site.slug}.html'))
    page = swap(page, 'placeholder="Team name, institute or preliminary username"',
                f'placeholder="Team name, institute, {site.column.lower()} or preliminary username"')
    page = swap(page, 'aria-label="Selection pool pages"', f'aria-label="{site.label} list pages"')
    page = swap(page, 'aria-label="Selection pool pages below table"', f'aria-label="{site.label} list pages below table"')
    page = swap_block(page, r'(?<=<select id="page" aria-label="Select page">).*?(?=</select>)', options)
    page = swap(page, '<span id="page-total">of 39</span>', f'<span id="page-total">of {pages}</span>')
    page = swap(page, 'Page 1 of 39', f'Page 1 of {pages}')
    page = swap(page, 'Showing teams 1–100 of 3,884. 100 teams per page.',
                f'Showing teams 1–{min(PAGE_SIZE, len(rows))} of {len(rows)}. 100 teams per page.')
    page = swap(page, 'aria-label="Final regional selection pool"', f'aria-label="{site.label} selected teams"')
    page = swap(page, '<caption>ICPC India Preliminary Contest 2026 — Final Regional Selection Pool</caption>',
                f'<caption>{site.event} — Selected Teams by Overall Standing</caption>')
    page = swap(page, '<th scope="col">Standing</th>', f'<th scope="col">Standing</th><th scope="col">{site.standing}</th>')
    page = swap(page, '<th scope="col">Institute Name(s)</th>',
                f'<th scope="col">Institute Name(s)</th><th scope="col">{site.column}</th>')
    page = swap_block(page, r'(?<=<tbody id="results">).*?(?=</tbody>)', '\n' + ''.join(rows))
    page = swap_block(page, r'<footer>.*?</footer>',
                      '<footer><p>Unofficial copy saved on 4 November 2026. Not run by ICPC or its organisers. '
                      f'Team list from <a href="{site.source}">{host}</a>. '
                      'Standings from the <a href="index.html">overall selection pool</a>. '
                      f'{site.standing} is calculated here and is not an official rank.{note}</p></footer>')
    # The two added columns move search to username, team, institute and the site's own column.
    page = swap(page, '[1,2,3].map', '[2,3,4,5].map')

    (ROOT / f'{site.slug}.html').write_text(page, encoding='utf-8')
    print(f'Wrote {site.slug}.html: {selected} selected, {on_waiting_list} waiting, {pages} pages')


def main():
    pool = json.loads((ROOT / 'pool.json').read_text(encoding='utf-8'))['rows']
    template = (ROOT / 'index.html').read_text(encoding='utf-8')
    for site in SITES:
        build_page(site, template, pool)


if __name__ == '__main__':
    main()
