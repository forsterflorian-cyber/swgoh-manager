#!/usr/bin/env python3
"""Parse complete Cloud Browser DOM exports; Python standard library only.

Usage: python3 scripts/parse-gac-browser-export.py EXPORT_DIR OUTPUT_JSON
Input: capture-manifest.json, CODE-history.html, CODE-roundN-{attacks,defenses}.html.
This is an offline parser, not an HTTP client or a browser-block workaround.
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path


class Node:
    def __init__(self, tag="root", attrs=(), parent=None):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.children = []

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk()

    def find(self, cls=None, **attrs):
        return [n for n in self.walk() if
                (cls is None or cls in n.attrs.get("class", "").split()) and
                all(n.attrs.get(k) == v for k, v in attrs.items())]

    def text(self):
        return " ".join(" ".join(c.text() if isinstance(c, Node) else c
                                 for c in self.children).split())


class DOM(HTMLParser):
    VOID = set("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if self.stack[-1].tag == tag and tag not in self.VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def one(node, cls=None, **attrs):
    matches = node.find(cls, **attrs)
    if len(matches) != 1:
        raise ValueError(f"Expected one {cls or attrs}, found {len(matches)}")
    return matches[0]


def optional_text(node, cls):
    matches = node.find(cls)
    return matches[0].text() if matches else None


def side(node):
    name = one(node, "gac-counters-battle-summary__side-name")
    # The name's first child contains the leader, followed by Insight/Counter links.
    def without_links(n):
        return " ".join(without_links(c) if isinstance(c, Node) and c.tag != "a"
                        else c if isinstance(c, str) else "" for c in n.children)
    leader = " ".join(without_links(name).split())
    units = []
    for u in node.find("gac-battle-unit-portrait"):
        if "gac-battle-unit-portrait--is-empty" in u.attrs.get("class", "").split():
            continue
        ids = [n.attrs["data-unit-def-tooltip-app"] for n in u.walk()
               if "data-unit-def-tooltip-app" in n.attrs]
        if len(ids) != 1:
            raise ValueError(f"Unit identity missing/ambiguous for {leader}: {ids}")
        def number(cls):
            value = optional_text(u, cls)
            return int(value) if value and value.isdigit() else None
        gear = [int(m[1]) for n in u.walk() for c in n.attrs.get("class", "").split()
                if (m := re.fullmatch(r"character-portrait__gframe--tier-(\d+)", c))]
        combat = re.search(r"gac-battle-unit-portrait--combat-(\d+)", u.attrs.get("class", ""))
        units.append({"id": ids[0], "relic": number("character-portrait__relic"),
                      "gear": gear[0] if gear else None,
                      "combatType": int(combat[1]) if combat else None,
                      "zetas": number("character-portrait__zeta"),
                      "omicrons": number("character-portrait__omicron"),
                      "defeated": "gac-battle-unit-portrait__portrait--is-dead" in u.attrs.get("class", ""),
                      "bars": [n.attrs.get("style") for n in u.find("unit-bars__fill")]})
    if not leader or not units:
        raise ValueError("Missing team leader or units")
    datacrons = [json.loads(n.attrs["data-player-datacron-tooltip-app"])
                 for n in node.walk() if "data-player-datacron-tooltip-app" in n.attrs]
    return {"leader": leader, "units": units, "datacron": datacrons[0] if datacrons else None}


def battles(doc, panel_id):
    panel = one(doc, id=panel_id)
    result = []
    for index, b in enumerate(panel.find("gac-counters-battle-summary"), 1):
        stats = {one(n, "gac-counters-battle-summary__stat-label").text():
                 one(n, "gac-counters-battle-summary__stat-value").text()
                 for n in b.find("gac-counters-battle-summary__stat")}
        if stats.get("Outcome") not in {"Win", "Loss", "Draw", "Retreat"}:
            raise ValueError(f"Unknown outcome: {stats}")
        zone = one(b, "gac-zone-layout")
        paths = [n for n in zone.walk() if n.tag == "path"]
        active = [i for i, n in enumerate(paths) if "gac-zone-layout--is-active" in n.attrs.get("class", "").split()]
        if len(active) != 1:
            raise ValueError("Missing/ambiguous zone")
        times = [n.attrs["datetime"] for n in b.walk() if n.tag == "time" and "datetime" in n.attrs]
        if len(times) != 1:
            raise ValueError("Missing/ambiguous battle timestamp")
        league = [n.attrs.get("src", "") for n in b.walk()
                  if "gac-counters-battle-summary__league-icon-division" in n.attrs.get("class", "")]
        counter_links = [n.attrs["href"] for n in b.walk() if n.tag == "a" and
                         re.match(r"/gac/(?:ship-)?counters/", n.attrs.get("href", ""))]
        result.append({"index": index, "outcome": stats["Outcome"],
                       "banners": int(stats["Banners"]), "attempt": int(stats["Attempt"]),
                       "date": times[0], "duration": stats.get("Duration") or None,
                       "leagueIcon": league[0] if league else None,
                       "zone": {"svgPathIndex": active[0], "svgPath": paths[active[0]].attrs["d"]},
                       "attacker": side(one(b, "gac-counters-battle-summary__side--attacker")),
                       "defender": side(one(b, "gac-counters-battle-summary__side--defense")),
                       "counterLinks": ["https://swgoh.gg" + h for h in counter_links]})
    return result


def holds(battles):
    """A hold is an observed failed attack, never an un-attacked placement."""
    groups = {}
    for b in battles:
        defender = b["defender"]
        # Reinforcements/surviving members can change across attempts; zone+leader
        # identifies the defending team. Abort ambiguous attempt sequences below.
        key = (b["zone"]["svgPathIndex"], defender["units"][0]["id"])
        groups.setdefault(key, []).append(b)
    teams = []
    for key, rows in groups.items():
        rows.sort(key=lambda b: (b["attempt"], b["date"]))
        attempts = [b["attempt"] for b in rows]
        if attempts != list(range(1, len(rows) + 1)):
            raise ValueError(f"Incomplete/ambiguous attempt chain for {key}: {attempts}")
        wins = [b for b in rows if b["outcome"] == "Win"]
        if len(wins) > 1 or (wins and rows[-1]["outcome"] != "Win"):
            raise ValueError(f"Invalid victory order for {key}")
        failures = [b for b in rows if b["outcome"] != "Win"]
        teams.append({"zonePathIndex": key[0], "leader": rows[0]["defender"]["leader"],
                      "leaderId": key[1], "attempts": len(rows), "holds": len(failures),
                      "eventuallyDefeated": bool(wins), "undefeatedAfterAttacks": not bool(wins),
                      "battleIndexes": [b["index"] for b in rows]})
    return {"failedAttackAttempts": sum(t["holds"] for t in teams),
            "attackedTeams": len(teams),
            "teamsWithHolds": sum(t["holds"] > 0 for t in teams),
            "undefeatedAttackedTeams": sum(t["undefeatedAfterAttacks"] for t in teams),
            "unattackedTeams": None, "teams": teams}


def parse_export(folder):
    folder = Path(folder)
    manifest = json.loads((folder / "capture-manifest.json").read_text())
    checked = datetime.fromisoformat(manifest["capturedAt"].replace("Z", "+00:00"))
    result = {"schemaVersion": 1, "checkedAt": manifest["capturedAt"],
              "source": "SWGOH.GG public GAC history via ChatGPT Cloud Browser",
              "captureMethod": "rendered DOM HTML; anonymous; both tabs explicitly selected",
              "automation": {"interactiveCloudCaptureVerified": True,
                             "standaloneGitHubActionsVerified": False,
                             "scheduledCloudBrowserAvailabilityVerified": False},
              "definitions": {"holds": "Observed opponent Loss/Draw/Retreat attempts; Win is an opponent victory.",
                              "counter": "Observed attacker-vs-defender matchup, not a general counter recommendation.",
                              "defenseCoverage": "Only attacked defenses appear; un-attacked placements are unknown.",
                              "unitState": "Post-battle unit state; relic numbers are displayed site values, not Comlink tiers."},
              "accounts": {}}
    for name, code in {"Cutie": "112572244", "Eri": "473975423"}.items():
        rows = [r for r in manifest["rounds"] if r["code"] == code]
        if len(rows) != 3 or len({r["url"] for r in rows}) != 3:
            raise ValueError(f"Expected three distinct rounds for {name}")
        history_path = folder / f"{code}-history.html"
        history = DOM(history_path.read_text()).root
        title = next(n.text() for n in history.walk() if n.tag == "title")
        account = {"allyCode": code, "siteTitle": title, "status": "verified",
                   "rounds": [], "holdsVerified": True}
        result["accounts"][name] = account
        for r in sorted(rows, key=lambda r: r["url"], reverse=True):
            m = re.fullmatch(rf"https://swgoh.gg/p/{code}/gac-history/(O\d+)/([123])/", r["url"])
            if not m:
                raise ValueError(f"Unexpected URL: {r['url']}")
            event_id, round_no = m[1], int(m[2])
            links = [n for n in history.walk() if n.tag == "a" and n.attrs.get("href") == r["url"].replace("https://swgoh.gg", "")]
            if len(links) != 1:
                raise ValueError("Round missing from history index")
            listing = links[0].text()
            score_match = re.fullmatch(r"(.+) (\d+) to (\d+)", listing)
            if not score_match:
                raise ValueError(f"Missing final score: {listing}")
            ancestor = links[0]
            season = None
            for _ in range(8):
                if ancestor is None:
                    break
                headings = [n.text() for n in ancestor.walk() if n.tag == "h2" and re.search(r"Season \d+", n.text())]
                if len(headings) == 1:
                    season = headings[0]
                    break
                ancestor = ancestor.parent
            if not season or not re.search(r"\([35]v[35]\)", season):
                raise ValueError("Season/mode not proven by index")
            captures = {}
            evidence = []
            for tab_name, panel in [("attacks", "battles-attack"), ("defenses", "battles-defense")]:
                path = folder / f"{code}-round{round_no}-{tab_name}.html"
                raw = path.read_bytes()
                html = raw.decode()
                if "[Truncated]" in html or not html.rstrip().endswith("</html>"):
                    raise ValueError(f"Incomplete HTML: {path.name}")
                doc = DOM(html).root
                if not any(n.tag == "meta" and n.attrs.get("property") == "og:url" and n.attrs.get("content") == r["url"] for n in doc.walk()):
                    raise ValueError(f"Wrong page URL metadata: {path.name}")
                button = one(doc, id=panel + "-tab")
                if button.attrs.get("aria-selected") != "true":
                    raise ValueError(f"Tab not activated: {path.name}")
                captures[tab_name] = battles(doc, panel)
                if len(captures[tab_name]) != r[tab_name]:
                    raise ValueError(f"DOM/export count mismatch: {path.name}")
                for b in captures[tab_name]:
                    if datetime.fromisoformat(b["date"]) >= checked:
                        raise ValueError("Future battle timestamp")
                evidence.append({"file": path.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
            round_result = {"round": round_no, "eventId": event_id,
                            "eventStart": datetime.fromtimestamp(int(event_id[1:]) / 1000, timezone.utc).isoformat(),
                            "season": int(re.search(r"Season (\d+)", season)[1]),
                            "mode": re.search(r"([35]v[35])", season)[1],
                            "completion": "historical completed round selected and verified in Cloud Browser",
                            "url": r["url"], "opponent": score_match[1],
                            "score": [int(score_match[2]), int(score_match[3])],
                            "header": listing, "attack": captures["attacks"], "defense": captures["defenses"],
                            "holds": holds(captures["defenses"]),
                            "opponentHolds": holds(captures["attacks"]),
                            "counters": [{"direction": direction, "battleIndex": b["index"],
                                          "attackerLeader": b["attacker"]["leader"],
                                          "defenderLeader": b["defender"]["leader"],
                                          "outcome": b["outcome"], "attempt": b["attempt"],
                                          "banners": b["banners"], "won": b["outcome"] == "Win",
                                          "firstAttemptWin": b["outcome"] == "Win" and b["attempt"] == 1}
                                         for direction, values in [("ownAttack", captures["attacks"]), ("opponentAttack", captures["defenses"])] for b in values],
                            "htmlEvidence": evidence}
            account["rounds"].append(round_result)
        account["totals"] = {"attacks": sum(len(r["attack"]) for r in account["rounds"]),
                             "opponentAttacks": sum(len(r["defense"]) for r in account["rounds"]),
                             "holds": sum(r["holds"]["failedAttackAttempts"] for r in account["rounds"])}
    all_rounds = [r for a in result["accounts"].values() for r in a["rounds"]]
    events = {r["eventId"] for r in all_rounds}
    if len(events) == 1:
        result["eventId"] = all_rounds[0]["eventId"]
        result["eventStart"] = all_rounds[0]["eventStart"]
    return result


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    data = parse_export(sys.argv[1])
    output = Path(sys.argv[2])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    for name, account in data["accounts"].items():
        print(name, json.dumps(account["totals"]))
