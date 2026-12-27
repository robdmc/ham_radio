# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["duckdb==0.8.1"]
# ///
"""Who is on the air and where: distinct callsigns and their grid squares from a 10% sample of PSK Reporter spots, and towns in each square from GeoNames (cities5000, CC BY 4.0). Writes stations.json (git-ignored: real callsigns). Only counts of common patterns ever reach model.bin.

  uv run stations.py [spots.ddb]     the database is opened read-only; two or three minutes the first time, then it reuses raw/stations/
"""
import duckdb, sys, os, re, json, random, hashlib, collections as co
DB = sys.argv[1] if len(sys.argv) > 1 else "../../../psk_reporter_data/spots.ddb"; R = "raw/stations/"; os.makedirs(R, exist_ok=True); con = None
def pull(name, what, who, more=""):
    global con
    if os.path.exists(R + name): return
    if con is None: con = duckdb.connect(DB, read_only=True); con.execute(f"pragma threads=4; pragma memory_limit='5GB'; pragma temp_directory='{R}tmp'")
    con.execute(f"copy (select upper({who}_callsign) as cs, {what}, count(distinct flow_start_seconds//86400) as ndays from rob tablesample system (10 percent) where {who}_callsign is not null {more} group by 1) to '{R}{name}' (format parquet)")
pull("calls.parquet", "count(*) as spots", "sender")
for w in ("sender", "receiver"): pull(f"grid_{w}.parquet", f"mode(upper({w}_locator)) as loc", w, f"and length({w}_locator)>=4")
CALL = re.compile(r"^([A-Z]{1,2}|[0-9][A-Z]|[A-Z][0-9]|3D2|3DA)([0-9])([0-9]*[A-Z]{1,4})$"); PLAIN = re.compile(r"^([A-Z]{1,2}|[0-9][A-Z]|[A-Z][0-9])([0-9])([A-Z]{1,4})$"); GRID = re.compile(r"^[A-R]{2}[0-9]{2}([A-X]{2})?")
rows = lambda f, c: duckdb.sql(f"select cs, {c} from '{R}{f}' where ndays >= 2").fetchall()          # heard on two days: a real station, not a decoding slip
tests = set(re.findall(r"[A-Z0-9]+", " ".join(m.upper() for v in json.load(open("test.json"))["qso"].values() for m in v)))
days = {}
for c, n in rows("calls.parquet", "ndays"):
    p = c.split("/"); b = p[0] if len(p[0]) > 3 else p[-1]
    if CALL.match(b) and b not in tests: days[b] = max(n, days.get(b, 0))                              # each callsign once, with or without /P
part = lambda c: int(hashlib.md5(c.encode()).hexdigest(), 16) % 120; held = {c for c in days if part(c) < 12}; tune = {c for c in days if 12 <= part(c) < 21}
grid = {}
for f in ("grid_sender.parquet", "grid_receiver.parquet"):
    for c, l in sorted(rows(f, "loc")):
        b = c.split("/")[0]; m = GRID.match(l)
        if PLAIN.match(b) and b not in tests and m and (b not in grid or len(m[0]) > len(grid[b])): grid[b] = m[0]
def square(la, lo): a = lo + 180; b = la + 90; return chr(65 + int(a // 20)) + chr(65 + int(b // 10)) + str(int(a % 20 // 2)) + str(int(b % 10))
town = co.defaultdict(list)
for l in open(R + "cities5000.txt", encoding="utf8"):
    f = l.rstrip("\n").split("\t"); n = f[2]
    if 2 < len(n) < 22 and f[6] == "P" and all(c.isalpha() or c in " -'." for c in n): town[square(float(f[4]), float(f[5]))].append((n + (", " + f[10] if f[8] == "US" else ""), int(f[14] or 0) + 1000))
json.dump(dict(train=sorted(set(days) - held - tune), held=sorted((c, days[c]) for c in held), tune=sorted(tune), grid=dict(sorted(grid.items())), town={k: sorted(v, key=lambda x: -x[1])[:12] for k, v in sorted(town.items())}), open("stations.json", "w"))
print(f"{len(days)} callsigns: {len(days) - len(held) - len(tune)} to learn from, {len(tune)} to tune with, {len(held)} held back for testing; {len(grid)} stations with a square; {len(town)} squares with towns")
