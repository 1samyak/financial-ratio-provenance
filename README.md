# Financial ratio provenance

When a pipeline computes a financial ratio, it should be possible to trace both inputs back to their original scales, reporting dates, currency, scope and source. Otherwise, a perfectly valid division can combine unrelated filing numbers.

```sh
python financial_ratio_provenance.py example.json
```

The [example](example.json) returns a net margin of 0.08 after aligning scale multipliers and a current ratio of 2 from matching balance-sheet dates. Cash conversion is unavailable: the operating cash-flow statement covers half a year while the input profit covers a full year. The output retains both source records and the reason.

## Available formulas

| Name | Numerator / denominator | Basis |
| --- | --- | --- |
| net_margin | Net profit / revenue | Flow |
| operating_margin | Operating profit / revenue | Flow |
| cash_conversion | Operating cash flow / net profit | Flow |
| current_ratio | Current assets / current liabilities | Stock |
| debt_to_equity | Interest-bearing debt / total equity | Stock |

Use a `fields` mapping keyed by input name; each record needs entity, scope, currency, basis, scale, value, source, plus start/end dates for flows or one date for a stock. The optional `ratios` array chooses formulas. A nonpositive denominator, absent field or metadata disagreement returns an unavailable ratio with an explicit reason. Negative numerators are permitted.

These are deterministic diagnostics, not an issuer rating. The program never fills gaps, converts currency, rescales reporting periods or infers scope. Standard library only, Python 3.10+. Decimal values serialize as strings. `python -m unittest -v`. MIT.
