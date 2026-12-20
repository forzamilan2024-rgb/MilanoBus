#!/usr/bin/env python3
"""Scarica il GTFS del Comune di Milano e genera data/ con fermate e orari PROGRAMMATI
per oggi e domani. Uso: python3 build_gtfs.py [cartella_output] [gtfs.zip locale]"""
import csv, io, json, os, sys, zipfile, urllib.request, datetime as dt
from collections import defaultdict
from zoneinfo import ZoneInfo
URL = "https://dati.comune.milano.it/gtfs.zip"
out = sys.argv[1] if len(sys.argv) > 1 else "site"
zpath = sys.argv[2] if len(sys.argv) > 2 else "gtfs.zip"
if not os.path.exists(zpath):
    print("Scarico", URL); urllib.request.urlretrieve(URL, zpath)
z = zipfile.ZipFile(zpath); names = set(z.namelist())
def rows(n):
    with z.open(n) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"))
def sec(t):
    h, m, s = t.split(":"); return int(h) * 3600 + int(m) * 60 + int(s)
def active(day):
    ds, wd, a = day.strftime("%Y%m%d"), day.strftime("%A").lower(), set()
    if "calendar.txt" in names:
        for r in rows("calendar.txt"):
            if r["start_date"] <= ds <= r["end_date"] and r[wd] == "1": a.add(r["service_id"])
    if "calendar_dates.txt" in names:
        for r in rows("calendar_dates.txt"):
            if r["date"] == ds:
                (a.add if r["exception_type"] == "1" else a.discard)(r["service_id"])
    return a
today = dt.datetime.now(ZoneInfo("Europe/Rome")).date()
act = [active(today), active(today + dt.timedelta(days=1))]
routes = {r["route_id"]: r["route_short_name"] or r["route_long_name"]
          for r in rows("routes.txt") if r.get("route_type", "3") in ("0", "3", "11")}
trips = {}
for r in rows("trips.txt"):
    if r["route_id"] in routes:
        for i in (0, 1):
            if r["service_id"] in act[i]:
                trips.setdefault(r["trip_id"], []).append((i, routes[r["route_id"]], r.get("trip_headsign", "")))
dep = defaultdict(list)
for r in rows("stop_times.txt"):
    tr = trips.get(r["trip_id"])
    if tr and r["departure_time"]:
        s = sec(r["departure_time"])
        for i, line, head in tr: dep[r["stop_id"]].append([s + 86400 * i, line, head])
stops = []
os.makedirs(os.path.join(out, "data", "s"), exist_ok=True)
for r in rows("stops.txt"):
    d = dep.get(r["stop_id"])
    if not d: continue
    d.sort()
    sid = r["stop_id"].replace("/", "_")
    stops.append([sid, r.get("stop_code", ""), r["stop_name"], float(r["stop_lat"]), float(r["stop_lon"]),
                  sorted({x[1] for x in d})])
    with open(os.path.join(out, "data", "s", sid + ".json"), "w") as f:
        json.dump({"d": today.isoformat(), "t": d}, f, separators=(",", ":"), ensure_ascii=False)
with open(os.path.join(out, "data", "stops.json"), "w") as f:
    json.dump({"date": today.isoformat(), "stops": stops}, f, separators=(",", ":"), ensure_ascii=False)
print(len(stops), "fermate generate per", today)
