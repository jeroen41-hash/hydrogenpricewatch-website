#!/usr/bin/env python3
"""Scrape ACER CHEST dataitem 963: a daily time series (Jan 2024 onward) of
estimated hydrogen production cost by technology — Alkaline electrolysis
(a green-hydrogen proxy), SMR with CCS (blue proxy), and SMR without CCS
(grey proxy).

-> json/acer_cost_trend.json

This is the only real multi-technology cost *trend* on the site (everything
else is a single point-in-time benchmark or, for CEGH, a single country's
forward curve) — summarised as first/latest value and change per
technology rather than the full ~2500-row series, which is more than a
static homepage needs.

Same pattern as the other ACER CHEST scrapers: plain server-rendered table,
no login/export flow needed.
"""
import json
import os
import time
import requests
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_DIR = os.path.join(ROOT, "json")

HEADERS = {"User-Agent": "HydrogenPriceWatchBot/1.0 (+https://hydrogenpricewatch.com)"}

URL = "https://aegis.acer.europa.eu/chest/dataitems/963/view"
TABLE_ID = "datasetTable1528"

TECH_LABEL = {
    "Alcaline": "Green (alkaline electrolysis)",
    "SMR with CCS": "Blue (SMR + CCS)",
    "SMR without CCS": "Grey (unabated SMR)",
}


def fetch_table(url, table_id):
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    table = soup.find("table", id=table_id)
    if not table:
        raise ValueError(f"table {table_id} not found at {url}")
    rows = []
    for tr in table.find_all("tr"):
        cells = [c.get_text(strip=True) for c in tr.find_all(["th", "td"])]
        if cells:
            rows.append(cells)
    return rows


def main():
    rows = fetch_table(URL, TABLE_ID)
    data_rows = rows[1:]
    series = {}
    for date_str, tech, eur_kg, eur_mwh in data_rows:
        series.setdefault(tech, []).append({
            "date": date_str,
            "eur_per_kg": float(eur_kg),
            "eur_per_mwh": float(eur_mwh),
        })

    technologies = {}
    for tech, points in series.items():
        points.sort(key=lambda p: tuple(reversed(p["date"].split("/"))))
        first, last = points[0], points[-1]
        technologies[tech] = {
            "label": TECH_LABEL.get(tech, tech),
            "first": first,
            "latest": last,
            "change_eur_per_kg": round(last["eur_per_kg"] - first["eur_per_kg"], 2),
            "num_points": len(points),
        }

    out = {
        "status": "ok",
        "source": "ACER CHEST — evolution of hydrogen production cost estimates by technology",
        "source_url": URL,
        "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "unit": "EUR/kg (and EUR/MWh)",
        "note": "Modelled daily cost estimates, not live market prices. Technologies are used here as proxies for green (alkaline electrolysis), blue (SMR+CCS) and grey (unabated SMR) hydrogen.",
        "technologies": technologies,
    }
    with open(os.path.join(JSON_DIR, "acer_cost_trend.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote acer_cost_trend.json ({len(technologies)} technologies, "
          f"{sum(t['num_points'] for t in technologies.values())} total points)")


if __name__ == "__main__":
    main()
