# Zippto Night Owl

Run: put the dataset CSVs in `data/`, then `pip install duckdb pandas scipy && python run.py`, then `python experiment.py` and `python scenario.py`.

## Data quality (340,249 raw rows)
| Issue | Rows | Fix |
|---|---|---|
| UTC timestamps (`legacy_pos`, trailing Z) | 102,224 | +5h30m to IST before any night/day or launch filter |
| City spellings (9 variants) | 102,359 | mapped to 4 names |
| Refunds as negative rows, id ending `-R` | 10,128 | suffix removed, joined to parent order as `refund` |
| Duplicate rows (same order id and status) | 3,702 | one kept |
| Test orders (`is_test`, 917 raw) | 900 left after dedup | removed |

Row counts: 340,249 raw, 336,547 after dedup, 335,647 after test removal
(316,981 delivered, 10,005 refunded, 8,661 cancelled).

## Assumptions
- Margin follows `cost_sheet.json`: 22% x (GMV - discount) + delivery fee - rider - packaging - store. Refunds are not deducted.
- Night store cost: 16 stores x 56 nights x INR 2,300, spread over night delivered orders.
- Refunds belong to the parent order's time band.

## Answers
| # | Answer |
|---|---|
| 1 | 316,981 |
| 2 | Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52 |
| 3 | 16.89% |
| 4 | Night 475.08; day 575.30 |
| 5 | Night 80.31%; day 66.58% |
| 6 | Night -21.52; day 97.17 |
| 7 | Hyderabad (-52.14) |
| 8 | 85.72% |
| 9 | Night 2.719%; day 1.810% |
| 10 | 3,702 |
| 11 | 102,224 |
| 12 | Free 0.7467, control 0.6501, lift 14.85% |

Queries: `sql/02_questions.sql`, in the same order.

Dashboard: `streamlit run app.py`. Report and CFO memo: `report.pdf`.
