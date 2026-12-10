# Alerts

Sheet `alerts`: counts of alerts raised, investigated and validated, for each ward on each day. 1,740 rows = 30 wards × 58 days (2 March to 28 April 2026). No blanks, no duplicates, and the counts are always consistent (validated ≤ investigated ≤ alerts).

This sheet is the source for surveillance performance indicators, and it is the **most up-to-date signal of the trend** in the whole workbook.

[[_TOC_]]

## The funnel

| Stage | Count | Share of previous stage |
|---|---|---|
| Alerts raised | 118,543 | |
| Investigated | 110,704 | 93.4% |
| Validated | 64,182 | 58.0% |
| In the line list (de-duplicated) | 51,672 | 80.5% |
| Tested | 49,744 | 96.3% |
| Confirmed | 8,640 | 17.4% of tested |

## Over time

| ISO week | Starting | Alerts | Investigated | Validated | Investigated % | Validated % of investigated |
|---|---|---|---|---|---|---|
| 10 | 2 March | 12,070 | 11,294 | 5,634 | 93.6% | 49.9% |
| 11 | 9 March | 11,971 | 11,133 | 5,569 | 93.0% | 50.0% |
| 12 | 16 March | 11,958 | 11,168 | 5,518 | 93.4% | 49.4% |
| 13 | 23 March | 12,149 | 11,338 | 5,821 | 93.3% | 51.3% |
| 14 | 30 March | 12,485 | 11,641 | 6,121 | 93.2% | 52.6% |
| 15 | 6 April | 13,769 | 12,862 | 7,212 | 93.4% | 56.1% |
| 16 | 13 April | 15,802 | 14,752 | 9,109 | 93.4% | 61.7% |
| 17 | 20 April | 20,869 | 19,511 | 13,837 | 93.5% | 70.9% |
| 18 (2 days only) | 27 April | 7,470 | 7,005 | 5,361 | 93.8% | 76.5% |

Reading this:

- **Before the outbreak took hold there were already about 12,000 alerts a week**, half of which passed validation. That is the background of other illnesses.
- **Alerts per day more than doubled**, from about 1,720 in early March to 3,854 on 28 April.
- **The investigation rate did not drop** as the workload doubled: it stays at 93% to 94% every week.
- **The share validated rises** from 50% to 76%, because a growing share of alerts are true cases, which pass validation.

## By place

Sorted by investigation rate, lowest first.

| Ward | Health zone | Alerts | Investigated % | Validated % of investigated | Alerts per 1,000 population |
|---|---|---|---|---|---|
| Dateri | Ostan | 1,450 | 81.7% | 57.3% | 128 |
| Feka | Lifelo | 401 | 83.3% | 61.4% | 309 |
| Velbelfe | Ostan | 3,857 | 83.3% | 56.4% | 134 |
| Feumlo | Ostan | 3,194 | 84.1% | 56.0% | 130 |
| Ostsa | Lifelo | 5,826 | 84.8% | 61.9% | 150 |
| Marte | Renren | 2,635 | 85.2% | 54.8% | 133 |
| Lilo | Lifelo | 2,207 | 86.5% | 61.5% | 159 |
| Torve | Lifelo | 1,010 | 86.7% | 58.1% | 137 |
| Mimo | Lifelo | 8,995 | 86.9% | 55.8% | 129 |
| Pollitor | Renren | 1,518 | 87.8% | 54.2% | 131 |
| Nosmi | Renna | 930 | 88.4% | 61.3% | 155 |
| Zenmisa | Renren | 1,422 | 88.8% | 54.7% | 134 |
| Koli | Mita | 917 | 89.0% | 60.7% | 135 |
| Dukir | Renren | 4,161 | 89.7% | 55.0% | 128 |
| Veil | Ostan | 4,428 | 90.2% | 57.3% | 131 |
| Vami | Mita | 1,189 | 90.4% | 53.3% | 135 |
| Tabar | Ostan | 4,089 | 93.9% | 54.8% | 129 |
| Umanve | Renren | 3,990 | 94.1% | 56.5% | 132 |
| Feostfe | Ostan | 7,495 | 94.5% | 57.2% | 135 |
| Dabel | Lifelo | 8,863 | 95.1% | 65.6% | 167 |
| Lira | Renna | 7,087 | 95.3% | 57.1% | 136 |
| Nosbelli | Renna | 1,023 | 95.9% | 56.7% | 133 |
| Sanos | Renna | 3,260 | 96.4% | 56.5% | 133 |
| Vakir | Renna | 4,777 | 97.6% | 57.7% | 138 |
| Anrentor | Mita | 5,124 | 100.0% | 54.8% | 130 |
| Barko | Mita | 4,219 | 100.0% | 58.5% | 139 |
| Ilvelko | Mita | 11,977 | 100.0% | 59.0% | 143 |
| Kopolko | Renren | 8,785 | 100.0% | 57.6% | 138 |
| Renlo | Renna | 1,569 | 100.0% | 62.9% | 159 |
| Sakari | Mita | 2,145 | 100.0% | 58.6% | 139 |

| Health zone | Alerts | Investigated % | Validated % of investigated |
|---|---|---|---|
| Lifelo | 27,302 | 89.0% | 61.0% |
| Ostan | 24,513 | 89.7% | 56.5% |
| Renren | 22,511 | 93.8% | 56.2% |
| Renna | 18,646 | 96.2% | 57.8% |
| Mita | 25,571 | 99.2% | 57.9% |

Reading this:

- **Investigation rates are a fixed property of each ward.** A ward's rate in the last 7 days is within about 4 points of its rate over the whole period.
- **Six wards investigate every alert**; five wards miss about one in six.
- **Lifelo has the most cases and the lowest investigation rate.** Ostsa, the second most affected ward in Lifelo, investigates 85%. Cases there are probably under-counted relative to Mita, where almost every alert is investigated.
- Alerts per head are similar everywhere (about 130 per 1,000 over the period) and rise where the outbreak is most intense (Dabel 167, Lilo 159, Renlo 159, Nosmi 155, Ostsa 150). Feka's 309 is a small-population effect.

## The gap between validated alerts and the line list

The sheet has 64,182 validated alerts. The line list has 51,672 records. The brief says the line list "contains every investigated and validated alert up to the end of 28 April". These do not obviously agree.

What the data shows:

| Alert dates | Validated alerts | Line list records by onset, adjusted for missing onset dates | Gap |
|---|---|---|---|
| 2 March to 14 April | 38,179 | 38,057 | 122 |
| 15 to 28 April | 26,003 | 13,614 | 12,389 |

- Up to mid-April, validated alerts on a date and line list records with onset on that date match closely. So **date of alert is, in effect, date of onset**.
- From 15 April the line list falls behind, and the shortfall grows every day up to 28 April.

Our reading: the alerts sheet counts an alert on its alert date as soon as it is validated, whereas the line list only gains the record when it is "investigated and entered", a median of 4 days after onset. The gap is the same reporting delay that makes the onset curve droop. We have asked the organisers to confirm ([Open Questions](../Project/Open-Questions.md), O3).

Whatever the cause, the practical point stands:

> [!IMPORTANT]
> For "what is happening this week", use the alerts sheet. Validated alerts stood at 2,719 on 28 April against a pre-outbreak level of about 800 a day, and were still rising.

## Validated alerts above background

A rough indicator of true case numbers by day, free of reporting delay: validated alerts minus the level seen in the first two weeks (800 a day).

| Date | Validated | Above background |
|---|---|---|
| 15 April | 1,293 | 493 |
| 18 April | 1,368 | 568 |
| 21 April | 1,711 | 911 |
| 24 April | 2,089 | 1,289 |
| 26 April | 2,417 | 1,617 |
| 28 April | 2,719 | 1,919 |

This doubles about every 6 days. It is an indicator, not a case count: it assumes the background of other illnesses stayed constant.

## What a SitRep can take from this sheet

| Indicator | Definition |
|---|---|
| Alerts raised in period | Sum of `alerts` |
| Investigation rate | `investigated` ÷ `alerts`, by ward and zone |
| Validation rate | `validated` ÷ `investigated` |
| Current trend | 7-day sum of `validated` compared with the previous 7 days |
| Wards needing surveillance support | Wards with investigation rate under 90% |
