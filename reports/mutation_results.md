# Mutation results

| Mutation | Description | hand-written | synthetic | All tests |
|---|---|---|---|---|
| M1 | fee cap 50 -> 60 | killed | killed | killed |
| M2 | fee per day 2 -> 1 | killed | killed | killed |
| M3 | student limit 3 -> 4 | killed | survived | killed |
| M4 | student period 14 -> 15 | killed | killed | killed |
| M5 | overdue check removed | killed | killed | killed |
| M6 | overdue starts on due date | killed | killed | killed |
| M7 | two renewals allowed | killed | survived | killed |
| M8 | min year 1450 -> 1451 | killed | killed | killed |
| M9 | ISBN weights swapped | killed | killed | killed |
| M10 | apostrophe not allowed in names | killed | killed | killed |
| M11 | Turkish I folding removed (the original defect) | killed | killed | killed |
| M12 | returned copy not put back | killed | killed | killed |
| M13 | limit check off by one | killed | survived | killed |
| M14 | one free late day | killed | killed | killed |
| Total killed | | 14/14 | 11/14 | 14/14 |
