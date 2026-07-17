#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""名古屋市バス GTFS-JP オープンデータから timetable.json を生成する。

データ源: 名古屋市オープンデータカタログ（BODIK CKAN）
  データセット: 231002_7109030000_bus-gtfs-jp 【名古屋市】市バスGTFS-JPデータ
  ライセンス: CC BY 4.0（出典: 名古屋市交通局）

動作:
  1. CKAN package_show で最新の GTFS-JP zip リソースを特定
     （「YYYY年M月D日改正」をリソース名から読み、feed 期間が今日を含むものを採用）
  2. zip をダウンロードし、SEED の 4 バス停 × 路線マッピングに従って
     平日(wd)/土曜(sa)/日祝(su) の発車時刻（0時からの分。24時超は 25:10→1510）を抽出
  3. 内容が既存 timetable.json と実質同一（generated 以外）なら書き換えない
     → GitHub Actions 側は git diff の有無だけ見ればよい

usage: python update_timetable.py [--force]
"""
import csv
import io
import json
import re
import sys
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

CKAN_API = "https://data.bodik.jp/api/3/action/package_show?id=231002_7109030000_bus-gtfs-jp"
JST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent
OUT_JSON = ROOT / "timetable.json"
OUT_STAMP = ROOT / "last_update.txt"

# GTFS service_id → アプリの曜日区分（この5路線は特殊ダイヤ service を使わない）
DAY_BY_SERVICE = {"平日": "wd", "土曜": "sa", "日休": "su"}

# SEED（index.html）の stop id / route id → GTFS の (stop_id, route_id, direction_id)
# stop_id はのりば別。2026-03-28 改正 feed で実データから確認済み:
#   32007903=地下鉄自由ケ丘のりば2  32007904=地下鉄自由ケ丘のりば1
#   22330101=自由ケ丘三丁目のりば5  22330500=自由ケ丘三丁目のりば4
#   21050301=桜通本町のりば1        21050701=桜通本町のりば2
#   41200004=名古屋駅のりば10
#   千種巡回(9011): dir=0 左まわり=谷口方面 / dir=1 右まわり=新池町・本山方面
MAPPING = [
    {"id": "s-jiyugaoka", "routes": [
        {"id": "r1", "label": "千種巡回（谷口方面）",           "stop_id": "32007904", "route_id": "9011", "direction_id": "0"},
        {"id": "r2", "label": "千種巡回（新池町・本山方面）",   "stop_id": "32007903", "route_id": "9011", "direction_id": "1"},
        {"id": "r3", "label": "星丘11（星ケ丘方面）",           "stop_id": "32007904", "route_id": "1711", "direction_id": "0"},
        {"id": "r4", "label": "池下11（池下方面）",             "stop_id": "32007903", "route_id": "1811", "direction_id": "0"},
        {"id": "r5", "label": "猪・名（名古屋大学・妙見町方面）", "stop_id": "32007903", "route_id": "5501", "direction_id": "1"},
        {"id": "r6", "label": "猪・名（猪高車庫方面）",         "stop_id": "32007904", "route_id": "5501", "direction_id": "0"},
    ]},
    {"id": "s-jiyugaoka3", "routes": [
        {"id": "r1", "label": "基幹2（名古屋駅方面）",   "stop_id": "22330101", "route_id": "0002", "direction_id": "0"},
        {"id": "r2", "label": "基幹2（猪高車庫方面）",   "stop_id": "22330500", "route_id": "0002", "direction_id": "1"},
    ]},
    {"id": "s-sakuradorihonmachi", "routes": [
        {"id": "r1", "label": "基幹2（猪高車庫方面・帰り）", "stop_id": "21050301", "route_id": "0002", "direction_id": "1"},
        {"id": "r2", "label": "基幹2（名古屋駅方面）",       "stop_id": "21050701", "route_id": "0002", "direction_id": "0"},
    ]},
    {"id": "s-nagoyaeki", "routes": [
        {"id": "r1", "label": "基幹2（猪高車庫方面・帰り）", "stop_id": "41200004", "route_id": "0002", "direction_id": "1"},
    ]},
]


def http_get(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": "tsuginobus-updater/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.read()


def pick_resources(pkg):
    """zip リソースを「改正日」降順で返す。改正日が読めないものは末尾。"""
    cands = []
    for res in pkg["resources"]:
        if res.get("format", "").upper() != "ZIP":
            continue
        m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日改正", res.get("name", ""))
        key = f"{m.group(1)}{int(m.group(2)):02d}{int(m.group(3)):02d}" if m else "00000000"
        cands.append((key, res))
    cands.sort(key=lambda x: x[0], reverse=True)
    return [res for _, res in cands]


def read_gtfs(zip_bytes):
    zf = zipfile.ZipFile(io.BytesIO(zip_bytes))

    def rows(name):
        with zf.open(name) as fp:
            yield from csv.DictReader(io.TextIOWrapper(fp, encoding="utf-8-sig"))

    feed = next(rows("feed_info.txt"))

    need_stop_ids = {r["stop_id"] for s in MAPPING for r in s["routes"]}
    need_route_ids = {r["route_id"] for s in MAPPING for r in s["routes"]}

    # trip_id → (route_id, direction_id, day)  ※対象路線・通常ダイヤのみ
    trip_info = {}
    unknown_services = set()
    for t in rows("trips.txt"):
        if t["route_id"] not in need_route_ids:
            continue
        day = DAY_BY_SERVICE.get(t["service_id"])
        if day is None:
            unknown_services.add(t["service_id"])
            continue
        trip_info[t["trip_id"]] = (t["route_id"], t.get("direction_id", ""), day)

    # (stop_id, route_id, direction_id, day) → 分のセット
    times = {}
    for st in rows("stop_times.txt"):
        if st["stop_id"] not in need_stop_ids:
            continue
        info = trip_info.get(st["trip_id"])
        if info is None:
            continue
        if st.get("pickup_type", "") == "1":  # 降車専用（終点等）は除外
            continue
        dep = st.get("departure_time") or st.get("arrival_time")
        if not dep:
            continue
        h, m, _ = dep.split(":")
        key = (st["stop_id"], info[0], info[1], info[2])
        times.setdefault(key, set()).add(int(h) * 60 + int(m))

    return feed, times, unknown_services


def build(feed, times):
    stops = []
    for s in MAPPING:
        routes = []
        for r in s["routes"]:
            tt = {}
            for day in ("wd", "sa", "su"):
                key = (r["stop_id"], r["route_id"], r["direction_id"], day)
                tt[day] = sorted(times.get(key, set()))
            routes.append({"id": r["id"], "label": r["label"], "times": tt})
        stops.append({"id": s["id"], "routes": routes})
    return {
        "generated": datetime.now(JST).isoformat(timespec="seconds"),
        "feed_version": feed["feed_version"],
        "feed_start_date": feed["feed_start_date"],
        "feed_end_date": feed["feed_end_date"],
        "source": "名古屋市交通局 市バスGTFS-JPデータ（CC BY 4.0）",
        "stops": stops,
    }


def same_content(new, path):
    """generated 以外が既存ファイルと同一なら True。"""
    if not path.exists():
        return False
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    a = {k: v for k, v in old.items() if k != "generated"}
    b = {k: v for k, v in new.items() if k != "generated"}
    return a == b


def main():
    force = "--force" in sys.argv
    today = datetime.now(JST).strftime("%Y%m%d")

    print("CKAN metadata...")
    pkg = json.loads(http_get(CKAN_API))["result"]
    resources = pick_resources(pkg)
    if not resources:
        sys.exit("ERROR: no zip resource in CKAN dataset")

    chosen = None
    for res in resources:
        print(f"download: {res['name']}")
        zip_bytes = http_get(res["url"])
        feed, times, unknown = read_gtfs(zip_bytes)
        if feed["feed_start_date"] <= today <= feed["feed_end_date"]:
            chosen = (res, feed, times, unknown)
            break
        print(f"  skip: feed period {feed['feed_start_date']}-{feed['feed_end_date']} "
              f"does not cover today {today}")
    if chosen is None:
        print("WARN: no feed covers today; using the newest one")
        chosen = (res, feed, times, unknown)

    res, feed, times, unknown = chosen
    if unknown:
        print(f"NOTE: skipped non-regular services on target routes: {sorted(unknown)}")

    data = build(feed, times)

    total = 0
    for s in data["stops"]:
        for r in s["routes"]:
            n = {d: len(r["times"][d]) for d in ("wd", "sa", "su")}
            total += sum(n.values())
            flag = "  <-- WARN: no weekday times" if n["wd"] == 0 else ""
            print(f"  {s['id']}/{r['id']} {r['label']}: wd={n['wd']} sa={n['sa']} su={n['su']}{flag}")
    if total == 0:
        sys.exit("ERROR: extracted 0 departures — mapping or feed format changed?")

    if not force and same_content(data, OUT_JSON):
        print(f"no change (feed {data['feed_version']}); timetable.json not rewritten")
        return

    OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    OUT_STAMP.write_text(
        f"feed_version={data['feed_version']}\n"
        f"resource_id={res['id']}\n"
        f"resource_last_modified={res.get('last_modified', '')}\n"
        f"metadata_modified={pkg.get('metadata_modified', '')}\n"
        f"generated={data['generated']}\n",
        encoding="utf-8")
    print(f"wrote {OUT_JSON.name} (feed {data['feed_version']}, {total} departures)")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
