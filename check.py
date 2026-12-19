"""Check six CAR estimates using published daily abnormal returns."""
from math import fsum, isfinite
from src.car import ROOT, WINDOWS, csv_rows

DATES = ["2022-03-" + day for day in ("01","02","03","04","07","08","09","10")]


def aggregate(rows, day0, width):
    if [row["date"] for row in rows] != DATES:
        raise ValueError("Expected eight trading days in chronological order")
    i = DATES.index(day0)
    if not 0 <= width <= min(i, len(rows)-i-1):
        raise ValueError("Incomplete event window")
    values = [float(row["ar_pp"]) for row in rows]
    if not all(map(isfinite, values)):
        raise ValueError("Non-finite abnormal return")
    return fsum(values[i-width:i+width+1])


def main():
    rows = csv_rows(ROOT / "abnormal_returns.csv")
    for event in csv_rows(ROOT / "events.csv"):
        for width in WINDOWS:
            car = aggregate(rows, event["day0"], width)
            print(event["day0"], f"[{-width},{width}]", f"{car:.4f}")
            if round(car, 1) != float(event[f"prior_{width}"]):
                raise SystemExit("Unexpected CAR")


if __name__ == "__main__":
    main()
