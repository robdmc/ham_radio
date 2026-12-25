#!/usr/bin/env python3
"""See which HF bands are open, using a public UberSDR receiver. Listens only; needs no packages.

  bands.py receivers          receivers offering the widest raw IQ, nearest first
  bands.py now                rank the bands at this moment, next to what's usual at this hour
  bands.py day                typical FT8 strength for each band and hour of the day
  bands.py spectrum 40m       live band picture and free channels in the automatic segments
  bands.py gateways           where Winlink gateways running Mercury (stock DATAC3 and more) listen

"FT8" is the receiver's own ft8_snr figure: how far FT8 activity stands above the noise.
It shows that signals are reaching this receiver, not that a particular path is open.
"""
import argparse, json, statistics, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

DIRECTORY = "https://instances.ubersdr.org/api/instances"
GATEWAYS = "https://rmsradar.ku0hn.radio/api/gateways"   # unofficial map of Winlink's public list
BANDS = ["160m", "80m", "60m", "40m", "30m", "20m", "17m", "15m", "12m", "10m"]
# US automatic segments, 47 CFR 97.221(b), kHz. Recheck before any on-air use.
AUTO = {"80m": [(3585, 3600)], "40m": [(7100, 7105)], "30m": [(10140, 10150)],
        "20m": [(14095, 14099.5), (14100.5, 14112)], "17m": [(18105, 18110)],
        "15m": [(21090, 21100)], "12m": [(24925, 24930)], "10m": [(28120, 28189)]}
CHANNEL_HZ = 700   # DATAC3 spacing from the handoff (provisional)
CLEAR_DB = 6       # a channel is free if nothing in it is this far above the noise


def get(url, **query):
    if query:
        url += "?" + urllib.parse.urlencode(query)
    request = urllib.request.Request(url, headers={"User-Agent": "band-explorer"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def history(base, days):
    """{band: {UTC hour: median ft8_snr}} over the last `days` complete days."""
    dates = get(f"{base}/api/noisefloor/dates")["dates"][:days]
    def rows(job):
        band, date = job
        try:
            return band, get(f"{base}/api/noisefloor/trend", date=date, band=band) or []
        except OSError as error:
            print(f"warning: no {band} history for {date} ({error})", file=sys.stderr)
            return band, []

    hours = {band: {} for band in BANDS}
    with ThreadPoolExecutor(5) as pool:  # few at a time: these are volunteers' receivers
        for band, found in pool.map(rows, [(b, d) for b in BANDS for d in dates]):
            for row in found:
                hours[band].setdefault(int(row["timestamp"][11:13]), []).append(row["ft8_snr"])
    result = {band: {h: statistics.median(v) for h, v in by_hour.items()} for band, by_hour in hours.items()}
    return result, dates


def receivers(args):
    rows = [r for r in get(DIRECTORY)["instances"] if "iq192" in r["public_iq_modes"] or "iq96" in r["public_iq_modes"]]
    for r in sorted(rows, key=lambda r: r["distance"]):
        widest = max(int(m[2:] or 12) for m in r["public_iq_modes"])
        print(f"{widest:>4} kHz  SNR {r['snr_1_8_30_mhz']:>2}  {r['available_clients']}/{r['max_clients']} free  "
              f"{r['public_url']:<42} {r['location']}")


def now(args):
    latest = get(f"{args.receiver}/api/noisefloor/latest")
    usual, dates = history(args.receiver, args.days)
    hour = datetime.now(timezone.utc).hour
    print(f"{datetime.now().astimezone():%a %H:%M %Z}, usual = same hour over {len(dates)} days\n")
    print(f"{'band':<6}{'FT8 now':>9}{'usual':>8}{'noise':>9}{'busy':>7}   automatic segment, kHz")
    for band in sorted((b for b in BANDS if b in latest), key=lambda b: -latest[b]["ft8_snr"]):
        x, u = latest[band], usual[band].get(hour)
        segments = ", ".join(f"{a:g}-{b:g}" for a, b in AUTO.get(band, [])) or "none"
        print(f"{band:<6}{x['ft8_snr']:>6.0f} dB{'-' if u is None else format(u, '.0f'):>5} dB"
              f"{x['p10_db']:>9.0f}{x['occupancy_pct']:>6.1f}%   {segments}")


def day(args):
    usual, dates = history(args.receiver, args.days)
    print(f"Median FT8 strength in dB over {len(dates)} days, by local hour ({datetime.now().astimezone():%Z})\n")
    print("hour " + "".join(f"{b:>6}" for b in BANDS) + "   best")
    midnight = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    for h in range(24):
        utc = (midnight + timedelta(hours=h)).astimezone(timezone.utc).hour
        values = {b: usual[b][utc] for b in BANDS if utc in usual[b]}
        best = sorted(values, key=values.get, reverse=True)[:3]
        print(f"{h:02}   " + "".join(f"{values[b]:>6.0f}" if b in values else f"{'-':>6}" for b in BANDS) + "   " + " ".join(best))


def spectrum(args):
    s = get(f"{args.receiver}/api/noisefloor/fft", band=args.band)
    data, start, width = s["data"], s["start_freq"], s["bin_width"]
    noise = statistics.quantiles(data, n=10)[0]
    level = lambda lo, hi: max(data[max(0, int((lo - start) // width)):max(1, int(-((start - hi) // width)))], default=noise) - noise
    print(f"{args.band} at {s['timestamp'][:19]}Z, peak dB above noise\n")
    step = (s["end_freq"] - start) / 40
    for i in range(40):
        db = level(start + i * step, start + (i + 1) * step)
        print(f"{(start + i * step) / 1000:>9.1f} {db:>4.0f} {'#' * round(max(db, 0))}")
    for lo, hi in AUTO.get(args.band, []):
        n = int((hi - lo) * 1000 // CHANNEL_HZ)
        free = [lo * 1000 + (i + .5) * CHANNEL_HZ for i in range(n)
                if level(lo * 1000 + i * CHANNEL_HZ, lo * 1000 + (i + 1) * CHANNEL_HZ) < CLEAR_DB]
        print(f"\nAutomatic segment {lo:g}-{hi:g}: {len(free)} of {n} channels free")
        print("  centers, kHz: " + " ".join(f"{f / 1000:.2f}" for f in free))


def gateways(args):
    """Mercury gateways are listed under VARA; only the service code tells them apart."""
    operators, channels = {}, []
    for g in get(GATEWAYS):
        for c in g["channels"]:
            if c["frequency_hz"] < 30e6:
                kind = "Mercury" if "MERCURY" in (c["service_code"] + c["mode"]).upper() else c["mode_family"]
                operators.setdefault(kind, set()).add(g["base_callsign"])
                if kind == "Mercury":
                    channels.append((c["center_frequency_hz"], g["callsign"], c["mode"], c["gridsquare"]))
    print("HF gateway operators: " + ", ".join(f"{k} {len(v)}" for k, v in sorted(operators.items(), key=lambda i: -len(i[1]))))
    print("\nMercury channels, center MHz. A gateway normally transmits only when called.")
    for hz, call, mode, grid in sorted(channels):
        print(f"{hz / 1e6:>9.4f}  {call:<10} {mode:<12} {grid}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["receivers", "now", "day", "spectrum", "gateways"])
    p.add_argument("band", nargs="?", default="40m", choices=BANDS)
    p.add_argument("--receiver", default="https://ubersdr.k3gmq.com", help="receiver URL (default: %(default)s)")
    p.add_argument("--days", type=int, default=5, help="days of history (default: 5)")
    args = p.parse_args()
    args.receiver = args.receiver.rstrip("/")
    try:
        globals()[args.command](args)
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Couldn't read the receiver: {error!r}")


if __name__ == "__main__":
    main()
