# Application checks for the two example programs

From the frozen application directory run `./verify.sh`. The script checks the manifest, recompiles the source with Goodboy in the project's temporary `work` directory, compares the results byte for byte and removes its temporary files. Set `GOODBOY` to select another installation of the same toolchain. The script needs Python 3 and either `sha256sum` or `shasum`.

Both programs accept a one-based decimal observation number. Standard input supplies x and y on successive lines and standard output returns one line per pair. Empty input succeeds. An unmatched final line or out-of-range number returns status 2. Without a number the two programs use the formats below.

## first · Bicycle dispatch manifest

The first line gives rack capacity and current depot inventory. Each subsequent line contains two distinct station names and their respective differences from target inventory. Separate fields with spaces or tabs. A positive difference means pickup and a negative one means delivery. Use short station names without whitespace. Each row is an independent round trip dispatched in file order. The vehicle unloads on returning to the depot. Counts are whole bicycles. Keeping individual quantities within one million is recommended.

Minimize bikes taken from the depot, then the sum of loads over the three legs. Keep input order if still tied. Output follows the direction of travel and gives loads on departure, leaving the first stop and returning to the depot. `cross` counts bikes delivered directly from the first listed station to the second. A negative value denotes the opposite direction. If rack space or inventory is insufficient, the entire trip is held. The program prints the required capacity and starting load without changing depot inventory. Two balanced stations require no trip.

Compare `first < cases/first.in` with `cases/first.out`. The following values were calculated independently.

| Stations | Decision and loads | Station transfers | Sum of leg loads | Depot afterward |
| --- | --- | ---: | ---: | ---: |
| Elm/Bay | Bay first, 2 → 5 → 0, direct transfer of 3 in reverse | 8 | 7 | 0 |
| Oak/Hill | Needs 3 from depot, insufficient stock | 0 | 0 | 0 |
| Park/Pier | Pier first, 0 → 2 → 8 | 8 | 10 | 8 |
| Loop/Gate | Needs 9 rack spaces, only 8 available | 0 | 0 | 8 |
| Lake/West | West first, 6 → 2 → 0 | 6 | 8 | 2 |
| Main/East | Both stations balanced | 0 | 0 | 2 |

Three trips ran and two were held. The totals are 22 bicycle transfers at stations and 25 bicycle loads across all legs. Two bicycles remain at the depot.

## second · Stereo sample checks

The headerless input has one frame of signed 16-bit samples per line in `left,right` form with no spaces around the comma. By default the program reports every 4096 frames and includes any final partial block. Peak positions count from frame 0 of the file. Ties go to the first occurrence. The `mid` and `side` fields give the respective absolute peaks. The `loss` field accumulates the magnitude of channel cancellation. The `similarity` field reports stereo similarity in parts per thousand, using twice the sum of products divided by the combined sum of squares and truncating toward zero. Silence is marked `silent`.

`second --ms < cases/second.in` exports reversible integer mid/side pairs. Expected output is in `cases/second.ms.out`. Mid is the floor of the average of left and right. Side is left minus right and needs 17 signed bits. Recover right as mid minus the floor of half the side value, and left as right plus side.

| Frame | Left, right | Mid, side | Sum of squares | Product | Cancellation |
| ---: | --- | --- | ---: | ---: | ---: |
| 0 | 3, 3 | 3, 0 | 18 | 9 | 0 |
| 1 | 4, −4 | 0, 8 | 32 | −16 | 4 |
| 2 | −5, 2 | −2, −7 | 29 | −10 | 2 |
| 3 | 0, 0 | 0, 0 | 0 | 0 | 0 |

For `second < cases/second.in`, the independently calculated output is in `cases/second.out`. The maximum magnitude is 5 at frame 2. Mid and side peaks are 3 and 8. Total cancellation is 6. Similarity is 2000 × (−17) ÷ 79, truncated toward zero to give −430.
