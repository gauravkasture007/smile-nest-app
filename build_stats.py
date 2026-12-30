"""Turn the Kaggle CSV into totals only. Usage: py build_stats.py KaggleV2-May-2016.csv"""
import csv, json, sys
from datetime import date

def build(path):
    groups = {"Days booked ahead": {}, "Age": {}, "Weekday": {}, "SMS (booked 3+ days ahead)": {}}
    total = missed = 0
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):  # patient IDs and health columns are never used
            wait = (date.fromisoformat(r["AppointmentDay"][:10]) - date.fromisoformat(r["ScheduledDay"][:10])).days
            age = int(r["Age"])
            if wait < 0 or age < 0:
                continue
            miss = r["No-show"] == "Yes"
            total += 1
            missed += miss
            keys = {"Days booked ahead": "Same day" if wait == 0 else "1-7" if wait <= 7 else "8-30" if wait <= 30 else "31+",
                    "Age": "0-17" if age < 18 else "18-39" if age < 40 else "40-59" if age < 60 else "60+",
                    "Weekday": date.fromisoformat(r["AppointmentDay"][:10]).strftime("%A")}
            if wait >= 3:
                keys["SMS (booked 3+ days ahead)"] = "Got SMS" if r["SMS_received"] == "1" else "No SMS"
            for g, k in keys.items():
                c = groups[g].setdefault(k, [0, 0])
                c[0] += 1
                c[1] += miss
    return {"total": total, "missed": missed, "groups": groups}

if __name__ == "__main__":
    with open("stats.json", "w") as out:
        json.dump(build(sys.argv[1]), out, indent=1)
    print("Wrote stats.json")
