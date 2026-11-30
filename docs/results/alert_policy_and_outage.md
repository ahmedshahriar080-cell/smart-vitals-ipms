# Alert policy and network outage

> Measured with the model as it was before ADR 4 (trained without long sensor dropouts). The final model's results are in [`scorecard.md`](scorecard.md).

## Alert policies (41 true Critical episodes, 30 unseen patients, 10 hours each)

|                                     |   alerts |   alerts per patient (10 h) |   episodes found |   episodes missed |   false alerts |   median alert time (min from episode start) |   latest alert (min after start) |   alerts over 10 min old when the episode began |   oldest such alert (min) |   longest missed episode (min) |
|:------------------------------------|---------:|----------------------------:|-----------------:|------------------:|---------------:|---------------------------------------------:|---------------------------------:|------------------------------------------------:|--------------------------:|-------------------------------:|
| A every Critical reading            |     1584 |                        52.8 |               41 |                 0 |            127 |                                           -2 |                                0 |                                               0 |                         0 |                              0 |
| B first Critical, one per episode   |       48 |                         1.6 |               41 |                 0 |             11 |                                           -2 |                                0 |                                              12 |                        73 |                              0 |
| C confirmed, one per episode (mine) |       39 |                         1.3 |               40 |                 1 |              4 |                                           -1 |                                1 |                                              11 |                        72 |                              1 |
| D three in a row, one per episode   |       38 |                         1.3 |               40 |                 1 |              3 |                                            0 |                                2 |                                               9 |                        71 |                              1 |

![Alert policies](alert_policies.png)

## Network outage, minute 120 to 150 (12 patients whose episode starts during it)

|                                        |   no outage |   cloud only |   edge buffer, oldest first |   edge buffer, Critical first |
|:---------------------------------------|------------:|-------------:|----------------------------:|------------------------------:|
| readings stored                        |        1320 |          960 |                      1320   |                        1320   |
| readings lost                          |           0 |          360 |                         0   |                           0   |
| patients alerted                       |          12 |           10 |                        12   |                          11   |
| patients never alerted                 |           0 |            2 |                         0   |                           1   |
| median delay added by the outage (min) |           0 |           16 |                        16.1 |                          16   |
| worst delay added (min)                |           0 |           28 |                        25   |                          25   |
| median seconds after network returns   |         nan |          180 |                         7   |                           0.5 |
| slowest, seconds after network returns |         nan |          240 |                        11.5 |                           2.5 |

Never alerted: {'no outage': [], 'cloud only': ['P060', 'P074'], 'edge buffer, oldest first': [], 'edge buffer, Critical first': ['P074']}

Phone's own warning: 12 of 12 episodes, median 0 minutes after the episode starts (worst 1).
