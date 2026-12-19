"""Recompute market-model CARs with Python 3.10+, using local CSV data."""
import argparse
import csv
import hashlib
import json
import math
from datetime import date
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = (0, 1, 3)
# Index vendor reports a carried-forward close, but JPX suspended the auction market.
NO_AUCTION = {"2020-10-01"}

def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def prices(path, field):
    result = {}
    for row in csv_rows(path):
        day = date.fromisoformat(row["date"]).isoformat()
        value = float(row[field])
        if day in result or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{path.name}: duplicate date or invalid price: {day}")
        result[day] = value
    return result

def write(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=fields)
        out.writeheader()
        out.writerows(rows)

def fit_case(case, data, events, market, sessions):
    stock = prices(data / f"{case}.csv", "adjusted_close")
    dates = [d for d in sessions if d not in NO_AUCTION]
    start = min(events, key=lambda e: e["day0"])["day0"]
    locations = {e["scenario"]: dates.index(e["day0"]) for e in events}
    anchor = dates.index(start)
    last = max(locations.values())
    if anchor < 251 or last + 3 >= len(dates):
        raise ValueError("Trading-day series does not cover [-251, latest Day 0 +3]")
    scope = dates[anchor - 251:last + 4]
    absent = [d for d in scope if d not in market or d not in stock]
    if absent:
        raise ValueError(f"Missing paired prices: {len(absent)} days; first {absent[0]}")
    extra = sorted((stock.keys() | market.keys()) - set(dates) - NO_AUCTION)
    if any(scope[0] <= d <= scope[-1] for d in extra):
        raise ValueError("A priced date conflicts with the supplied sessions")
    rs = [math.log(stock[b] / stock[a]) for a, b in zip(scope, scope[1:])]
    rm = [math.log(market[b] / market[a]) for a, b in zip(scope, scope[1:])]
    x, y = rm[:221], rs[:221]
    xm, ym = mean(x), mean(y)
    var = sum((v - xm) ** 2 for v in x)
    if var <= 0:
        raise ValueError("Market returns have no variance")
    beta = sum((a - xm) * (b - ym) for a, b in zip(x, y)) / var
    alpha = ym - beta * xm
    ar = [s - alpha - beta * m for s, m in zip(rs, rm)]
    residual_sd = math.sqrt(math.fsum(v*v for v in ar[:221]) / 219)
    outputs, daily = [], []
    for event in events:
        at = locations[event["scenario"]] - anchor + 250
        for w in WINDOWS:
            car = 100 * math.fsum(ar[at-w:at+w+1])
            prior = event[f"prior_{w}"]
            diff = car - float(prior) if prior else None
            outputs.append(dict(case=case, scenario=event["scenario"], day0=event["day0"],
                width=w, car_pp=car, prior_pp=prior, diff_pp=diff,
                rounds_to_prior=abs(diff) <= 0.050001 if diff is not None else None,
                estimator_anchor=start, estimation_start=scope[1], estimation_end=scope[221],
                n=221, alpha=alpha, beta=beta, residual_sd=residual_sd,
                indicative_t=car / (100 * residual_sd * math.sqrt(2*w+1)) if residual_sd else None,
                status=event["status"]))
        for offset in range(-3, 4):
            i = at + offset
            d = scope[i + 1]
            daily.append(dict(case=case,scenario=event["scenario"],relative_day=offset,date=d,
                equity_close=stock[d],topix_close=market[d],equity_log_return=rs[i],
                topix_log_return=rm[i],ar_pp=100*ar[i]))
    return outputs, daily

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--events", type=Path, default=ROOT / "events.csv")
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    events = csv_rows(args.events)
    if any(not e["day0"] for e in events):
        parser.error("Fill in the Day 0 dates in events.csv before running.")
    keys = [(e["case"], e["scenario"]) for e in events]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate case and scenario")
    market = prices(args.data / "topix.csv", "close")
    sessions = [date.fromisoformat(r["date"]).isoformat() for r in csv_rows(args.data / "sessions.csv")]
    if sessions != sorted(set(sessions)):
        raise ValueError("Session dates must be unique and ascending")
    results, daily, audit = [], [], []
    for case in dict.fromkeys(e["case"] for e in events):
        try:
            outputs, days = fit_case(case,args.data,[e for e in events if e["case"] == case],market,sessions)
        except (ValueError, KeyError, FileNotFoundError) as err:
            audit.append({"case":case,"status":"blocked","detail":str(err)})
            continue
        results.extend(outputs)
        daily.extend(days)
        audit.append({"case":case,"status":"calculated","detail":f"{len(outputs)} windows"})
    write(args.out / "car.csv", results, "case scenario day0 width car_pp prior_pp diff_pp rounds_to_prior estimator_anchor estimation_start estimation_end n alpha beta residual_sd indicative_t status".split())
    write(args.out / "daily_ar.csv", daily, "case scenario relative_day date equity_close topix_close equity_log_return topix_log_return ar_pp".split())
    write(args.out / "coverage.csv", audit, ["case","status","detail"])
    inputs = [args.events, *sorted(args.data.glob("*.csv"))]
    (args.out / "inputs_sha256.json").write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},indent=2)+"\n")
    for row in audit:
        print(row["case"],row["status"],row["detail"])
    if not results or any(r["status"] != "calculated" for r in audit):
        raise SystemExit("Recalculation incomplete. See coverage.csv")
    if any(r["rounds_to_prior"] is False for r in results):
        raise SystemExit("Price-based result differs from the reference. See car.csv")

if __name__ == "__main__":
    main()
