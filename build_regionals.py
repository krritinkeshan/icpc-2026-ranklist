#!/usr/bin/env python3
"""Build every page from the saved data.

Inputs, all next to this script:
  template.html    shared page shell
  pool.json        overall preliminary standings
  amritapuri.csv   teams selected for Amritapuri, as released by the site
  chennai.csv, kanpur.csv, mathura.csv
                   official final ranklists, joined to preliminary usernames
  members.csv      team members, with a Codeforces ID where one is confirmed

Stops with an error if a team is missing from the overall list or the template does not fit.
"""
import csv
import html
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent
PAGE_SIZE = 100
TEAM_SIZE = 3
SAVED_ON = '31 December 2026'
POOL_SOURCE = 'https://indiaicpc.in/selection_pool_2026.html'
AWF_RULE = 'https://wc.indiaicpc.in/'
MEMBERS_NOTE = ('Members are known for teams that played Kanpur or Mathura and for some others. '
                'A name that does not open has no confirmed Codeforces ID.')


@dataclass(frozen=True)
class Regional:
    slug: str       # page and CSV name
    name: str
    event: str
    dates: str
    source: str     # official list: the final ranklist once the contest is over
    column: str     # heading of the column taken from the site's selection list
    field: str      # CSV field shown in that column
    finished: bool = True


AMRITAPURI = Regional('amritapuri', 'Amritapuri', 'ICPC Amritapuri Onsite Round 2026', '1–2 January 2027',
                      'https://amritaicpc.in/selected-amritapuri', 'Site', 'Site', finished=False)
FINISHED = (
    Regional('chennai', 'Chennai', 'ICPC Chennai Region 2026', '10–11 December 2026',
             'https://icpcchennai.vercel.app/final-ranklist', 'Category', 'Category'),
    Regional('kanpur', 'Kanpur', 'ICPC Kanpur Regional 2026', '22–23 December 2026',
             'https://kanpur.indiaicpc.in/ranklist_2026.html', 'Selection Quota', 'Category'),
    Regional('mathura', 'Mathura', 'ICPC Mathura Regional 2026', '27–28 December 2026',
             'https://mathuraicpc.in/ranklist', 'Selection Quota', 'Category'),
)
NAV = (
    ('index.html', 'Overall'),
    *((f'{r.slug}.html', r.name) for r in (AMRITAPURI, *FINISHED)),
    *((f'{r.slug}-ranklist.html', f'{r.name} Ranklist') for r in FINISHED),
)


def read_csv(name):
    with open(ROOT / name, encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def text(value):
    return html.escape(str(value), quote=False)


def cell(value):
    return f'<td>{text(value)}</td>'


class Site:
    """All the saved data, checked and indexed by preliminary username."""

    def __init__(self):
        self.template = (ROOT / 'template.html').read_text(encoding='utf-8')
        pool = json.loads((ROOT / 'pool.json').read_text(encoding='utf-8'))
        self.pool_headings, self.pool = pool['head'], pool['rows']
        self.overall = {row[1]: row for row in self.pool}
        self.order = {row[1]: index for index, row in enumerate(self.pool)}
        self.teams = {r.slug: self.load_teams(r) for r in (AMRITAPURI, *FINISHED)}
        self.in_amritapuri = {team['Username'] for team in self.teams[AMRITAPURI.slug]}
        self.results = {r.slug: {team['Username']: team for team in self.teams[r.slug]} for r in FINISHED}
        # College -> its (team, regional) wins. Every other team of that college is out of the AWF race.
        self.winners = {}
        for regional in FINISHED:
            winner = next(team for team in self.teams[regional.slug] if team['Rank'] == '1')
            self.winners.setdefault(self.college(winner), []).append((winner, regional))
        self.members = {}
        for row in read_csv('members.csv'):
            self.members.setdefault(row['Username'], []).append((row['Member'], row['Codeforces ID']))
        self.check_members()

    def load_teams(self, regional):
        teams = read_csv(f'{regional.slug}.csv')
        for team in teams:
            team['Username'] = team['Username'].strip()
        usernames = [team['Username'] for team in teams]
        missing = [name for name in usernames if name not in self.overall]
        if missing:
            raise SystemExit(f'{len(missing)} {regional.name} teams are not in the overall list: {missing}')
        if len(set(usernames)) != len(usernames):
            raise SystemExit(f'{regional.slug}.csv has duplicate usernames')
        if regional.finished and [int(team['Rank']) for team in teams] != list(range(1, len(teams) + 1)):
            raise SystemExit(f'{regional.slug}.csv is not in rank order')
        return teams

    def check_members(self):
        unknown = [name for name in self.members if name not in self.overall]
        crowded = [name for name, members in self.members.items()
                   if max(sum(bool(member[i]) for member in members) for i in (0, 1)) > TEAM_SIZE]
        empty = [name for name, members in self.members.items() if not all(any(member) for member in members)]
        ids = [handle.lower() for members in self.members.values() for _, handle in members if handle]
        repeated = sorted({handle for handle in ids if ids.count(handle) > 1})
        if unknown or crowded or empty or repeated:
            raise SystemExit(f'members.csv: unknown teams {unknown}, over {TEAM_SIZE} names or IDs {crowded}, '
                             f'empty rows {empty}, repeated IDs {repeated}')

    def college(self, team):
        # The overall list spells each college one way; the regional sites do not.
        return self.overall[team['Username']][3]

    def team_cell(self, username, name, extra=''):
        """Team name, opening to its members. Each member with a confirmed Codeforces ID opens to show it."""
        members = self.members.get(username)
        if not members:
            return f'<td>{text(name)}{extra}</td>'
        link = lambda handle: f'<a href="https://codeforces.com/profile/{quote(handle, safe="")}">{text(handle)}</a>'
        items, unmatched = '', []
        for member, handle in members:
            if member and handle:
                items += f'<li><details><summary>{text(member)}</summary>{link(handle)}</details></li>'
            elif member:
                items += f'<li>{text(member)}</li>'
            elif len(members) <= TEAM_SIZE:
                items += f'<li>{link(handle)}</li>'
            else:  # the team's ID, but it is not known which named member it belongs to
                unmatched.append(link(handle))
        if unmatched:
            items += f'<li>Also in this team: {", ".join(unmatched)}</li>'
        return f'<td><details class="team"><summary>{text(name)}</summary><ul>{items}</ul></details>{extra}</td>'

    def write(self, page, *, headings, rows, team_column, college_column, username_column=None, search_columns,
              summary='', legend='', **values):
        marker = ' aria-current="page"'
        nav = ''.join(f'<a href="{href}"{marker if href == page else ""}>{label}</a>' for href, label in NAV)
        column_css = (f'td:nth-child({team_column + 1}){{font-weight:bold;min-width:200px;max-width:300px;white-space:normal;overflow-wrap:anywhere}}'
                      f'td:nth-child({college_column + 1}){{min-width:260px;max-width:360px;white-space:normal;overflow-wrap:anywhere}}')
        if username_column is not None:
            column_css += f'td:nth-child({username_column + 1}){{font-family:monospace}}'
        pages = math.ceil(len(rows) / PAGE_SIZE)
        values.update(
            nav=nav, column_css=column_css, rows='\n'.join(rows), row_count=f'{len(rows):,}',
            headings=''.join(f'<th scope="col">{text(heading)}</th>' for heading in headings),
            page_options=''.join(f'<option value="{n}">{n}</option>' for n in range(1, pages + 1)),
            page_count=pages, page_size=PAGE_SIZE, search_columns=json.dumps(search_columns),
            summary=f'\n<p>{summary}</p>' if summary else '', legend=f'{legend}\n' if legend else '')
        used = set(re.findall(r'\{\{(\w+)\}\}', self.template))
        if used != set(values):
            raise SystemExit(f'{page}: template and values differ: {sorted(used ^ set(values))}')
        filled = re.sub(r'\{\{(\w+)\}\}', lambda match: str(values[match[1]]), self.template)
        (ROOT / page).write_text(filled, encoding='utf-8')
        print(f'Wrote {page}: {len(rows):,} teams')

    def build_overall(self):
        rows = ['<tr>' + ''.join(map(cell, row[:2])) + self.team_cell(row[1], row[2]) + ''.join(map(cell, row[3:])) + '</tr>'
                for row in self.pool]
        self.write('index.html', title='Final Regional Selection Pool', heading='Final Regional Selection Pool',
                   description='Unofficial copy of the final regional selection pool for the ICPC India Preliminary Contest 2026.',
                   source=POOL_SOURCE, eyebrow='ICPC INDIA PRELIMINARY CONTEST 2026',
                   caption='ICPC India Preliminary Contest 2026 — Final Regional Selection Pool',
                   search_hint='Team name, institute, preliminary username, member or Codeforces ID',
                   headings=self.pool_headings, rows=rows,
                   username_column=1, team_column=2, college_column=3, search_columns=[1, 2, 3],
                   footer=f'Unofficial copy saved on {SAVED_ON}. Not run by ICPC or its organisers. For official updates, '
                          f'visit <a href="https://indiaicpc.in/">indiaicpc.in</a>. {MEMBERS_NOTE}')

    def build_teams(self, regional):
        """One regional's teams, sorted by overall preliminary standing."""
        teams = sorted(self.teams[regional.slug], key=lambda team: self.order[team['Username']])
        rows, seed, previous = [], 0, None
        for number, team in enumerate(teams, 1):
            overall = self.overall[team['Username']]
            # Teams tied overall share a seed, as they share a standing in the overall list.
            seed = seed if overall[0] == previous else number
            previous = overall[0]
            tag = ' <span class="tag">Women Only Slot</span>' if team.get('WomenOnly') == 'true' else ''
            rows.append('<tr>' + cell(overall[0]) + cell(seed) + cell(overall[1])
                        + self.team_cell(overall[1], team['Team Name'], tag) + cell(team['Institution'])
                        + cell(team[regional.field]) + ''.join(map(cell, overall[4:])) + '</tr>')
        kind = 'Participating' if regional.finished else 'Selected'
        count = f'{len(rows)} teams that took part' if regional.finished else f'{len(rows)} teams'
        seed_heading = f'{regional.name} Seed'
        self.write(f'{regional.slug}.html', title=f'{regional.name} {kind} Teams', heading=f'{kind} Teams',
                   description=f'Unofficial list of {kind.lower()} teams for the {regional.event}, sorted by overall standing.',
                   source=regional.source, eyebrow=regional.event.upper(),
                   summary=f'{count}, sorted by overall standing. Onsite: {regional.dates}.',
                   caption=f'{regional.event} — {kind} Teams by Overall Standing',
                   search_hint=f'Team name, institute, {regional.column.lower()}, preliminary username, member or Codeforces ID',
                   headings=['Standing', seed_heading, *self.pool_headings[1:4], regional.column, *self.pool_headings[4:]],
                   rows=rows, username_column=2, team_column=3, college_column=4, search_columns=[2, 3, 4, 5],
                   footer=f'Unofficial copy saved on {SAVED_ON}. Not run by ICPC or its organisers. '
                          f'Team list from <a href="{regional.source}">{urlsplit(regional.source).hostname}</a>. '
                          f'Standings from the <a href="index.html">overall selection pool</a>. {seed_heading} orders these teams by '
                          f'preliminary standing. It is calculated here and is not an official rank. {MEMBERS_NOTE}')

    def other_regional(self, regional, team):
        """Left-hand cell, and whether the team did better at another finished regional.

        Better means more problems solved, or the same number and a better rank.
        """
        if team['Username'] in self.in_amritapuri:
            return cell('(In Amritapuri)'), False
        result = lambda entry: (-int(entry['Problems Solved']), int(entry['Rank']))
        for other in FINISHED:
            there = self.results[other.slug].get(team['Username'])
            if other is not regional and there:
                better = result(there) < result(team)
                return (f'<td>{"Better in " if better else ""}{other.name} <span class="detail">'
                        f'{there["Problems Solved"]} solved, rank {there["Rank"]}</span></td>'), better
        return cell(''), False

    def build_ranklist(self, regional):
        """One finished regional's official results, marked for the Asia West Finals race."""
        teams = self.teams[regional.slug]
        has_centres, has_problems = any(t['Centre'] for t in teams), any(t['Problems'] for t in teams)
        rows = []
        for team in teams:
            other, better = self.other_regional(regional, team)
            wins = self.winners.get(self.college(team), [])
            own = [place.name for winner, place in wins if winner['Username'] == team['Username']]
            out = bool(wins) and not own
            extra = ''.join(f' <span class="tag">{name} winner</span>' for name in own)
            if out:
                topped = ' and '.join(f'“{text(winner["Team Name"])}” topped {place.name}' for winner, place in wins)
                extra = f'<span class="note">Out of AWF race: college team {topped}</span>'
            row_class = ' class="out"' if out else ' class="better"' if better else ''
            rows.append(f'<tr{row_class}>' + other + cell(team['Rank'])
                        + self.team_cell(team['Username'], team['Team Name'], extra) + cell(team['Institution'])
                        + (cell(team['Centre']) if has_centres else '')
                        + ''.join(cell(team[field]) for field in ('Problems Solved', 'Total Time', 'Penalty'))
                        + (cell(team['Problems'].replace(' ', '')) if has_problems else '')
                        + cell(self.overall[team['Username']][0]) + '</tr>')
        headings = ['Other Regional', 'Rank', 'Team', 'Institute', *(['Centre'] if has_centres else []),
                    'Solved', 'Total Time', 'Penalty', *(['Problems'] if has_problems else []), 'Prelims Standing']
        legend = (
            '<ul class="legend">'
            '<li><span class="swatch out"></span>Out of the AWF (Asia West Finals) race: another team from the same college topped a regional. '
            f'<a href="{AWF_RULE}">Asia West rules</a> leave out a champion college\'s other teams.</li>'
            '<li><span class="swatch better"></span>The team did better at another regional it already played: more problems solved, '
            'or the same number and a better rank.</li>'
            f'<li><strong>(In Amritapuri)</strong> The team is still to play at Amritapuri on {AMRITAPURI.dates}.</li></ul>')
        self.write(f'{regional.slug}-ranklist.html', title=f'{regional.name} Final Ranklist', heading='Final Ranklist',
                   description=f'Unofficial copy of the {regional.event} final ranklist, marked for the Asia West Finals race.',
                   source=regional.source, eyebrow=regional.event.upper(),
                   summary=f'{len(rows)} teams. Onsite: {regional.dates}.', legend=legend,
                   caption=f'{regional.event} — Final Ranklist',
                   search_hint='Team name, institute, centre, member or Codeforces ID' if has_centres else 'Team name, institute, member or Codeforces ID',
                   headings=headings, rows=rows, team_column=2, college_column=3,
                   search_columns=[0, 2, 3, 4] if has_centres else [0, 2, 3],
                   footer=f'Unofficial copy saved on {SAVED_ON}. Not run by ICPC or its organisers. '
                          f'Results from <a href="{regional.source}">{urlsplit(regional.source).hostname}</a>. '
                          f'The AWF, better-result and Amritapuri marks are added here and are not official. {MEMBERS_NOTE}')


def main():
    site = Site()
    site.build_overall()
    for regional in (AMRITAPURI, *FINISHED):
        site.build_teams(regional)
    for regional in FINISHED:
        site.build_ranklist(regional)


if __name__ == '__main__':
    main()
