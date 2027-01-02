# Learning the search order

First-pass full-grid validation dropped from 90 cold to 84 learned when remembered expansions crowded out search. This revision stores no expressions. After a pass, four flags classify mixed signs, large magnitude, many zeros and overlap with simple inputs. The state holds 192 bytes of counts for three root-operation classes. Ignore short programs and wrong answers. Smooth across neighboring feature groups. When evidence favors addition, subtraction or bounds, try absolute value, bounds beyond squares and coordinate combinations early. Both conditions use identical operations. A shared sign-normalized index uses one target-minus-column query per positive term to cover a sum and both differences.

| Variant | Cold passes | Learned passes | Learned errors |
|---|---:|---:|---:|
| sign, sign merge and squares |99|99|1|
| route, skip rare roots |99|94|1|
| extra, expanded absolute value |101|101|1|
| focus, broad branches |101|101|2|
| trim, compact branches |101|104|1|
| always, fixed early scheduling |104|104|1|
| final, fixed improvement with learned scheduling |104|104|1|

trim gained tasks 106, 107 and 122. Fixed early scheduling also solved them, so the cold baseline includes it. The frozen course scored 97 correct, 1 wrong and 2 abstentions. Both development conditions on 120 tasks gave 104 correct, 1 wrong and 15 abstentions. Learning reduced attempts by 6.2%, from 752085 to 705654. CPU fell from 51309 to 49321 microseconds. No increase in correct answers was observed. On task 120 a simple polynomial predicted −9 at (−5,26) against −11. The new check covers only 128 points and can miss errors. Full-grid verification remains necessary.

Count each `k_try` expression, residual lookup, bound mask lookup, absolute anchor lookup, divisibility filter and bound classification once. Hit construction adds a charge. Hash index writes and deduplication are memory operations. Routing uses only target features. Replay with `shasum -a 256 -c freeze.sha256` and `nice -n 15 python3 -B practice.py > repeat.csv`. Versioned code, raw CSV and summaries are in logs. First-pass feedback is in failures.csv.
