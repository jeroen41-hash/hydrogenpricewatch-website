#!/usr/bin/env python3
"""Scrape ACER CHEST dataitem 984: levelised cost of hydrogen produced by
electrolysers using grid electricity, broken down per EU Member State
(same European Hydrogen Observatory LCOH calculator family as dataitem 970,
already used for acer_country_lcoh.json, but this one covers all 27
countries with a single consistent total per country instead of 5
electricity-price thresholds for just Germany and Spain).

-> json/acer_grid_lcoh_countries.json

Same pattern as acer_lcoh_scraper.py / iea_cost_scraper.py: the dataset is
already server-rendered in a plain HTML table, no login/export flow needed.
"""
import json
import os
import time
import requests
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_DIR = os.path.join(ROOT, "json")

HEADERS = {"User-Agent": "HydrogenPriceWatchBot/1.0 (+https://hydrogenpricewatch.com)"}

URL = "https://aegis.acer.europa.eu/chest/dataitems/984/view"
TABLE_ID = "datasetTable1546"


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
    countries = {}
    for country, component, eur_kg, eur_mwh in data_rows:
        if component != "Total levelised cost of hydrogen":
            continue
        countries[country] = {
            "eur_per_kg": float(eur_kg),
            "eur_per_mwh": float(eur_mwh),
        }
    out = {
        "status": "ok",
        "source": "ACER CHEST — LCOH via grid electricity, by EU Member State (European Hydrogen Observatory calculator)",
        "source_url": URL,
        "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "unit": "EUR/kg (and EUR/MWh)",
        "note": "Electrolyser LCOH assuming grid-average electricity, modelled per country. Not a live price — a periodic cost estimate.",
        "countries": countries,
    }
    with open(os.path.join(JSON_DIR, "acer_grid_lcoh_countries.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote acer_grid_lcoh_countries.json ({len(countries)} countries)")


if __name__ == "__main__":
    main()
