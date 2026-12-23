"""Compute common financial diagnostics with explicit period, basis, source and scale lineage."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from decimal import Decimal, InvalidOperation


def number(value, label):
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{label}: expected a finite number")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{label}: expected a finite number") from None
    if not result.is_finite():
        raise ValueError(f"{label}: expected a finite number")
    return result


def nonnegative(value, label):
    result = number(value, label)
    if result < 0:
        raise ValueError(f"{label}: cannot be negative")
    return result


def iso(value):
    if not isinstance(value, str):
        raise ValueError("date must be YYYY-MM-DD")
    parsed = date.fromisoformat(value)
    if str(parsed) != value:
        raise ValueError("date must be YYYY-MM-DD")
    return parsed


def identifier(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: nonempty text required")
    return value.strip()


# Ratio definitions require exact observation match, including time basis.
# Balance ratios expect point-in-time inputs; flow ratios expect period inputs.
FORMULAS={
    "net_margin":("net_profit","revenue","flow"),
    "operating_margin":("operating_profit","revenue","flow"),
    "cash_conversion":("operating_cash_flow","net_profit","flow"),
    "current_ratio":("current_assets","current_liabilities","stock"),
    "debt_to_equity":("interest_bearing_debt","total_equity","stock"),
}


def parse(row):
    basis=row["basis"]
    if basis=="flow":
        st,en=iso(row["start"]),iso(row["end"])
        if en<st:raise ValueError("invalid interval")
        period=(str(st),str(en))
    elif basis=="stock":
        period=(str(iso(row["date"])),)
    else:raise ValueError("basis must be flow or stock")
    scale=number(row["scale"],"scale")
    if scale<=0:raise ValueError("positive scale required")
    meta=(identifier(row["entity"],"entity"),identifier(row["scope"],"scope"),
          identifier(row["currency"],"currency").upper(),basis,period)
    return {"meta":meta,"value_base":number(row["value"],"value")*scale,
            "source":identifier(row["source"],"source"),"scale":scale}


def analyze(data):
    fields=data["fields"]
    if not isinstance(fields,dict):
        raise ValueError("fields must be an object")
    parsed={key:parse(value) for key,value in fields.items()}
    chosen=data.get("ratios",list(FORMULAS))
    if not isinstance(chosen,list) or not chosen or len(set(chosen))!=len(chosen):
        raise ValueError("ratios must be a unique nonempty list")
    result={}
    for key in chosen:
        if key not in FORMULAS:
            raise ValueError(f"unknown ratio: {key}")
        numerator,denominator,basis=FORMULAS[key]
        row={"formula":f"{numerator} / {denominator}","status":"unavailable","value":None}
        present=[x for x in [numerator,denominator] if x in parsed]
        row["inputs"]={x:parsed[x] for x in present}
        if len(present)!=2:
            row["reason"]="missing input"
        else:
            a,b=parsed[numerator],parsed[denominator]
            if a["meta"]!=b["meta"] or a["meta"][3]!=basis:
                row["reason"]="entity, currency, scope, basis or period mismatch"
            elif b["value_base"]<=0:
                row["reason"]="denominator must be positive"
            else:
                row["status"]="computed"
                row["value"]=a["value_base"]/b["value_base"]
        result[key]=row
    return {"ratios":result}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON input file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            data = json.load(sys.stdin, parse_float=Decimal)
        else:
            with open(args.input, encoding="utf-8") as stream:
                data = json.load(stream, parse_float=Decimal)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        report = analyze(data)
        print(json.dumps(report, default=str, indent=2, sort_keys=True))
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
