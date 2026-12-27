# Public quality benchmark

This file is the full version of the [benchmark on gridpin.dev](https://gridpin.dev/from/github/bench): the same
sets, with every count, the significance tests and the fingerprints of the data, so anyone can check the
numbers.

The question is always the same: **does the first answer land within 150 m of the true address?** An empty
answer counts as a miss. Each engine gets the identical query, one answer per query, one run per engine.

## How we measure

- **Independent truth.** The reference coordinate never comes from the data GridPin ships; a set whose truth
  copies any engine's source is thrown out before comparing.
- **Same input for everyone.** GridPin, Photon and Nominatim get the identical query. Nominatim is the public
  service, queried at most once per second. Photon is either the public service or a local instance of the
  country's OpenStreetMap extract — each country below says which.
- **No small samples as results.** Every set shown has at least 1,000 rows; empty answers stay in the
  denominator.
- **Mechanical distortions, not guesses.** Distortion rules are fixed before any engine answers and applied by
  a published hash, so no rule is tuned to a result.
- **Is the difference real?** Every comparison is checked with an exact paired two-sided McNemar test on the
  rows where only one of the two engines is right. A small *p* means the gap is beyond chance; a large *p*
  means this set cannot tell the two apart — which is **not proof of parity**.

## Germany · 2026-09-10 · 2 sets

**What we tested.** 2,000 real German addresses with known coordinates from two official registers — 1,000
public libraries (ISIL) and 1,000 electric-car charging stations (BNetzA) — in 15 of 16 Länder; **Bavaria is
not covered**. Rows were sealed on 2026-09-09, before the run, outside the development regression set and the
earlier 300-row sample. Each address was tested twice: as written (clean) and with one fixed mechanical
perturbation (dirty). The source families were used during development: **source-family independence is not
claimed**. This is registry-coordinate institution data, not a sample of human search traffic; charging-location
coordinates need not be building centroids.

**What it shows.** Clean addresses: GridPin 82.80%, Photon 83.15%, Nominatim 81.15% — GridPin and Photon are
level (not proof of parity); GridPin is ahead of Nominatim on this set. Dirty addresses: GridPin 82.10%, Photon
46.85%, Nominatim 15.85% — far beyond chance.

| Track | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1958 | 42 | 1280 | 1656 | 1851 | 1891 |
| clean | nominatim | 2000 | 1913 | 87 | 1241 | 1623 | 1853 | 1904 |
| clean | photon | 2000 | 1975 | 25 | 1250 | 1663 | 1907 | 1965 |
| dirty | gridpin | 2000 | 1953 | 47 | 1267 | 1642 | 1836 | 1876 |
| dirty | nominatim | 2000 | 376 | 1624 | 256 | 317 | 366 | 374 |
| dirty | photon | 2000 | 1266 | 734 | 710 | 937 | 1074 | 1105 |

Exact paired two-sided McNemar tests at ≤150 m:

| Track | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Photon | 95 | 102 | 1,561 | 242 | 0.6691367 | level — not proof of parity |
| clean | Nominatim | 121 | 88 | 1,535 | 256 | 0.0266263 | GridPin ahead |
| dirty | Photon | 767 | 62 | 875 | 296 | 1.65976e-155 | GridPin ahead |
| dirty | Nominatim | 1,346 | 21 | 296 | 337 | 7.50908e-366 | GridPin ahead |

Tiny p-values are reported in decimal scientific notation rather than floating-point zero. Neither comparison
establishes performance for arbitrary German traffic.

| Source (1,000 rows each) | GridPin clean / dirty ≤150 m | Photon clean / dirty | Nominatim clean / dirty |
|---|---:|---:|---:|
| ISIL libraries | 803 / 793 | 820 / 464 | 804 / 148 |
| BNetzA chargers | 853 / 849 | 843 / 473 | 819 / 169 |

Services: local Photon 1.2.0 (import 2026-08-22T23:04:06Z) and the public Nominatim; each supplied 4,000
successful responses, no retries, with before/after status receipts. Engine selection was frozen at
`0e98c8ad3f66134b10d6a8659f15fe99dfa93076`. The measured sheet and the release sheet have identical
non-metadata sections.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Clean 2,000-row corpus | `9dd8e146b1c2fb90b028b0632b8a02d76c9273d821763ca01fff822fbc9a4f4b` |
| Dirty 2,000-row corpus | `0b1719b75f59553dbb8ff897e784fe93d0fdb8b172bc5c0dd4576781f22c0674` |
| Measured GridPin binary | `27d8301a4c1620a855da82d73f46168569562b66336f6b427a452f1b05081abb` |
| Measured sheet | `64d032374aa568e644375bca1d0cd36dff3d12b0f74842146dd503fa3feef464` |
| Release sheet (metadata-only repack, 2026-09-10) | `c0ac3d0cbf3dbd480bff6aebd717e2df96e9f0a2eb4e83aeffde736fa42b18af` |
| GridPin clean raw stream | `9aaf83f71bebc39f3c5513618f8f1642060e80a94e98e76f8ef7beab2aff39aa` |
| GridPin dirty raw stream | `ba1b15812c4b34f3aed01ea5feab75142a7bd20e66565c4a76fbaa1155eccf43` |
| Nominatim clean responses | `883998f211867a1d863dc7b730742557175f38e0cfe3fa3f948163fc9ebc0c77` |
| Nominatim dirty responses | `bce5b9940f5dd98ed09af2b91a0651bb3b06c1555b3aefd1e6bf046e1eb8f364` |
| Photon clean responses | `46dcc5d7bd2aba7e2754725cbe21933d2f01a18f00d79a5521a63134c611982f` |
| Photon dirty responses | `b5d1c2050a60706c02f053324ba96c15565d886a42da2ea070867e8edd5a004a` |

</details>

## Spain · 2026-09-28 · 2 sets

**What we tested.** Spain was measured on several comparable sets; this file shows two of them: school addresses of
Andalusia and mechanically distorted addresses. **On clean Spanish addresses (51.0% vs 43.9%) and on the schools of the Canary Islands (39.5% vs 24.5%) Photon leads.**

- **Andalusia schools, 2,000 rows (clean).** Official school registry of the Junta de Andalucía (CC BY 4.0),
  Andalusia only. Rows whose degree and UTM coordinates in the registry disagree by more than 1 m were excluded
  before sampling. The registry does not document how the point was placed. Truth passed the dependence check
  against all three engines (share of answers within 50 m and exact coordinate matches).
- **Distorted Wikidata, 1,590 rows.** Spanish Wikidata items with a coordinate (P625); each query is
  mechanically perturbed, the truth coordinate is kept byte for byte. The parent queries include locality
  descriptions, so this is not a set of canonical addresses and not observed human noise. One parent row outside
  the Spanish country contour (Overture 2026-08-19.0, land and maritime union) is excluded equally for all three
  engines.

**What it shows.** Distorted addresses: GridPin 34.72%, Photon 29.56%, Nominatim 20.82% — GridPin ahead of
both, beyond chance, though by less than in Germany. Andalusia schools: GridPin 76.25% leads both
Photon 63.50% and Nominatim 60.80%, beyond chance (it reads the street type "C/" since v0.9.0).

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| andalusia | gridpin | 2000 | 1819 | 181 | 1168 | 1525 | 1749 | 1797 |
| andalusia | nominatim | 2000 | 1666 | 334 | 700 | 1216 | 1568 | 1613 |
| andalusia | photon | 2000 | 1938 | 62 | 726 | 1270 | 1760 | 1894 |
| distorted | gridpin | 1590 | 1066 | 524 | 395 | 552 | 755 | 975 |
| distorted | nominatim | 1590 | 511 | 1079 | 226 | 331 | 443 | 465 |
| distorted | photon | 1590 | 875 | 715 | 347 | 470 | 626 | 692 |

Exact paired two-sided McNemar tests at ≤150 m:

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| andalusia | Nominatim | 462 | 153 | 1,063 | 322 | 5.58647e-37 | GridPin ahead |
| andalusia | Photon | 424 | 169 | 1,101 | 306 | 2.97779e-26 | GridPin ahead |
| distorted | Nominatim | 353 | 132 | 199 | 906 | 2.60853e-24 | GridPin ahead |
| distorted | Photon | 306 | 224 | 246 | 814 | 0.000423861 | GridPin ahead |

Services: GridPin ran `batch -k 1`, one thread, on 2026-12-27 against the release sheet `spain.bin` (v0.3.0).
Andalusia competitors, 2026-09-25: public Nominatim 5.3.0 (`data_updated` 2026-09-25T02:01:59Z before and
after) and public Photon 1.3.0 (import 2026-09-19T23:03:26Z). Distorted competitors, 2026-09-21: public
Nominatim 5.3.0 (`data_updated` 2026-09-21T20:49:05Z before and after) and local Photon 1.2.0 (import
2026-09-12T23:03:36Z, Spain extract). Competitor answers were collected once and are not re-run for later
GridPin builds.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary (the engine of release v0.14.0; counted again on 2026-12-27) | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Measured sheet = release `spain.bin` v0.3.0 | `c671b9a46089e32580189ee3c5a65e024779691a50ab26e77f5639023994819b` |
| Andalusia queries | `5340fa7758f3e4dfb635aca80d6643b5912bbe63e0e0d9a7750f00366ba3f523` |
| Andalusia truth | `120fcb317d64960e47029ba88f491efb2d6a63e978a9ffc054a017b236198633` |
| Andalusia GridPin / Nominatim / Photon raw | `5916b4db7c5f3381647dabf68fd0856c4715bd25ce1b019f197adb610d9d5f3e` / `a9e46f982f399228d085bb22aed4e12e609e58bc769eb39539df252650711ed0` / `0e67abcfd7ab18f91bc808a93c0f06bff14d2fa4f68e805525a5c810cc63b979` |
| Distorted queries | `48502015916d75cee0136957f4b3ce418e2f2f6c2b0ccd65a9576537c19cb374` |
| Distorted truth | `cfd8e8f4bca7e9e85be3b894dd2387240360390fea318bc8338985d572ad9b08` |
| Distorted GridPin / Nominatim / Photon raw | `9a94bbd6c51a592b823a37e0ed83f867ec03bedcff046f10b9bcea56ffdb36ea` / `ee2d2a4f1f40ea2da19e2c748eb8fb63ea60b9782b517c75095745d22ae7d4f2` / `bbd1cda52929e9e9002d1ed44a53d5014cad8342144a3a9a1faa33adf3a6f824` |

</details>

## Brazil · 2026-10-06 · 3 sets

**What we tested.** Three retained sets with known coordinates: clean Wikidata and mechanically distorted
Wikidata (2,376 rows each) and the CNES health-facility register as typed (1,000). Two clean rows outside the
country contour are excluded equally for all three engines. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin 21.04% and Photon 19.82% are level (not proof of parity), both
well ahead of Nominatim 9.64%. Health-facility register: GridPin 36.80% leads both Photon 28.20% and Nominatim
20.70%, beyond chance. Clean addresses: on clean Brazilian addresses Photon leads too (25.5% vs 23.4%).

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2376 | 1555 | 821 | 273 | 557 | 979 | 1257 |
| clean | nominatim | 2376 | 1009 | 1367 | 172 | 412 | 783 | 884 |
| clean | photon | 2376 | 1494 | 882 | 311 | 607 | 1114 | 1271 |
| distorted | gridpin | 2376 | 1401 | 975 | 235 | 500 | 859 | 1122 |
| distorted | nominatim | 2376 | 514 | 1862 | 100 | 229 | 413 | 461 |
| distorted | photon | 2376 | 1206 | 1170 | 241 | 471 | 879 | 996 |
| cnes | gridpin | 1000 | 752 | 248 | 270 | 368 | 604 | 707 |
| cnes | nominatim | 1000 | 512 | 488 | 122 | 207 | 449 | 504 |
| cnes | photon | 1000 | 802 | 198 | 160 | 282 | 643 | 756 |

Exact paired two-sided McNemar tests at ≤150 m:

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| distorted | Nominatim | 380 | 109 | 120 | 1,767 | 3.58339e-36 | GridPin ahead |
| distorted | Photon | 284 | 255 | 216 | 1,621 | 0.227767 | level — not proof of parity |
| cnes | Nominatim | 246 | 85 | 122 | 547 | 2.71682e-19 | GridPin ahead |
| cnes | Photon | 202 | 116 | 166 | 516 | 1.63145e-06 | GridPin ahead |

Services: public Nominatim and public Photon, answers collected 2026-09-30 and retained; no new competitor
requests were made for the GridPin build measured on 2026-10-06. Top-1 great-circle distance to independent
truth, computed with `wikidata4_regress.py`.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary (the engine of release v0.14.0; counted again on 2026-12-27) | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Measured sheet = release `brazil.bin` v0.4.0 | `016e102debb05aafad0ae409c3a2acec478b60bb48b74d03210b80dc52d42a6d` |
| clean queries | `9809af6379a64e512768fbabb803fa877e8bf5ecb1ee8d917bba87ac849c7620` |
| clean truth | `1e56d8f5ad0b373846fdda874a9c3ddce42d11f38b4b0d9486b32fe8cfd7b79d` |
| clean gridpin raw | `bbfd86dde532a01c41de4d904c543d882894fb625c8f2a040c16b6339d34a6f7` |
| clean nominatim raw | `e9162abee36a515130cf23f1d68d1550189ab959de110b271a9bd5c75465293b` |
| clean photon raw | `031724c133299070a2fcec610474525d94b3fea4c1d55c50f69795db092a0f0f` |
| distorted queries | `3c18a1bb0af824b376a9e49f3ef5d61da9da6c82dcc6d46ad4866270a0d63d83` |
| distorted truth | `81d84bc238830b9f3fabdcd8bf71f2c9d9d7e11c970a3ed079c362902b8d357e` |
| distorted gridpin raw | `a8af144d9032b0928654544855b9957cb724adce6ee12ec553ce54cc3a61aa4a` |
| distorted nominatim raw | `7a6634335d3a14412d3ea8b3f5d5b4315546f7953578414f3c6edbc0c41d1acd` |
| distorted photon raw | `04c86c42aaacc64149742891e4355303240b173084f0ceaf0564ec3476e3d390` |
| cnes queries | `4517fba882a2c95df9d6d6afaae83c45dffcc3215b7e9773403cbda32bf9ab00` |
| cnes truth | `79d087f40a5f9a6279006112db497ea4faa5d9efedb85be388b11b6113ce4e93` |
| cnes gridpin raw | `a35816a4d7ca944827a4da680feb451003d58e124979779ac87457d2719046c9` |
| cnes nominatim raw | `83fa56d942b394cf9a4a880e19ea47038869b3b2a83f44290b924d4f8243f4d1` |
| cnes photon raw | `103ff5946a43fba642ada1f3ba56555a057eb570083bb8bcb3240dd429f6570c` |

</details>

## United States · 2026-10-23 · 3 sets

**What we tested.** Three retained sets with known coordinates: clean Wikidata and mechanically distorted Wikidata
(3,655 rows each) and the National Register of Historic Places as recorded (1,000). Rows outside the 50 states and
DC are excluded equally for all three engines. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin 37.37% leads Photon 28.45% and Nominatim 24.32%, beyond chance.
Historic-places register: GridPin 64.10% leads Photon 38.90% and Nominatim 52.30%, beyond chance. Clean addresses:
on clean US addresses Nominatim and Photon both lead (42.5% and 41.3% vs 39.5%). One nationwide sheet with point
addresses in 35 states and Census address ranges elsewhere; range answers are interpolated.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 3655 | 3486 | 169 | 853 | 1444 | 2120 | 2311 |
| clean | nominatim | 3655 | 3222 | 433 | 991 | 1553 | 2192 | 2338 |
| clean | photon | 3655 | 3490 | 165 | 1010 | 1510 | 2224 | 2482 |
| distorted | gridpin | 3655 | 3375 | 280 | 815 | 1377 | 1997 | 2181 |
| distorted | nominatim | 3655 | 1796 | 1859 | 571 | 889 | 1330 | 1427 |
| distorted | photon | 3655 | 2864 | 791 | 698 | 1040 | 1601 | 1804 |
| nrhp | gridpin | 1000 | 921 | 79 | 494 | 673 | 803 | 854 |
| nrhp | nominatim | 1000 | 810 | 190 | 359 | 523 | 707 | 774 |
| nrhp | photon | 1000 | 880 | 120 | 271 | 389 | 642 | 783 |

Exact paired two-sided McNemar tests at ≤150 m:

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 358 | 467 | 1,086 | 1,744 | 0.000166484 | Nominatim ahead |
| clean | Photon | 481 | 547 | 963 | 1,664 | 0.0425801 | Photon ahead |
| distorted | Nominatim | 716 | 228 | 661 | 2,050 | 2.64776e-59 | GridPin ahead |
| distorted | Photon | 676 | 339 | 701 | 1,939 | 1.82256e-26 | GridPin ahead |
| nrhp | Nominatim | 202 | 52 | 471 | 275 | 4.71253e-22 | GridPin ahead |
| nrhp | Photon | 331 | 47 | 342 | 280 | 1.02529e-53 | GridPin ahead |

Services: public Nominatim and public Photon, answers collected 2026-10-20 and retained; no new competitor
requests were made for the GridPin build measured on 2026-10-23. Top-1 great-circle distance to independent
truth, computed with `wikidata4_regress.py`.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary (the engine of release v0.14.0; counted again on 2026-12-27) | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Measured sheet = release `usa.bin` v0.5.0 | `4f3422f4d95939aefbcf454ceebc9a8dd16f78f2a13c5e6660028ddfad712cc0` |
| clean queries | `f5e07a251a447508482fa1b9ead94c4c662d0f6c8f91a28e9eab5b1cf054549e` |
| clean truth | `a7ba4d3492c63372af5af98f6c791e1fa0eb83e61845f528596a944d7bae3dd9` |
| clean gridpin raw | `3f4727a1715534318f249775219f7f01c2d401a3f6572e8a431f1acf877b0a3b` |
| clean nominatim raw | `b88906d62ac4ba2104ad335e540a1d1d328edcdb9e0eeb924d8bfd4164d9b719` |
| clean photon raw | `e2d2c6cfdd065177895c7a9829c1e147f6b34115d06cfc869dcf26551dfda642` |
| distorted queries | `4159ca5da2e1945327268e89d5a7a7470c07b1e31811478887ce57ab4e14fc01` |
| distorted truth | `5a3e433784eb574b016e72704d4add23013f322cde24e78b5ea5b7e3acc26932` |
| distorted gridpin raw | `2c14034534ae13421c7626eb880034c8ed2b3dc8b1db0809c08b54ba2919bf9f` |
| distorted nominatim raw | `1aa04709b79dea7863559cdece240927926f8d8ea38fb9e6dc3078431bab557e` |
| distorted photon raw | `e5d9d74c3c0f869cf22688c77945259c0725add1d3f4bb2ee6c318192b224c2f` |
| nrhp queries | `661e364034b7efa66323d7f050840c14ec3013b628ae4b4d924a9e6fff901ce1` |
| nrhp truth | `d8db31e9c8b7286005589436f41177fca5c3fcfc2da829582cd1cddd88b5ec50` |
| nrhp gridpin raw | `0997191d27bcbe97ac8b2f5c4de72472ed5b0724e21de428f9d97a3170f2e50c` |
| nrhp nominatim raw | `45fe8cf55be0df4578061d3c793126fe4cff0d4a329365b7104923560dcdcead` |
| nrhp photon raw | `e4b3c98476ac16c529117920d3d261f04e42e32ecbb4c82f6b79a1f59266659c` |

</details>

## Canada · 2026-10-30 · 3 sets

**What we tested.** Three retained sets with known coordinates: clean Wikidata and mechanically distorted Wikidata
(2,785 rows each; three rows outside Canada excluded equally for all three engines) and 1,000 radio-station sites
from the ISED Technical and Administrative Frequency List, as recorded. These sets are not observed human search
traffic.

**What it shows.** Distorted addresses: GridPin 55.98% leads Photon 45.21% and Nominatim 32.68%, beyond chance.
Radio-station sites: GridPin 39.30% and Photon 39.30% are level (not proof of parity), both ahead of Nominatim
25.20%. Clean addresses: on clean Canadian addresses Photon leads (59.1% vs 57.7%; Nominatim 57.2%); the set cannot tell the three apart beyond chance. One
nationwide sheet with point addresses in all provinces and territories; answers carry the Canadian postal code.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2785 | 2704 | 81 | 1062 | 1606 | 1955 | 2051 |
| clean | nominatim | 2785 | 2587 | 198 | 1011 | 1593 | 1912 | 2035 |
| clean | photon | 2785 | 2751 | 34 | 1038 | 1646 | 1988 | 2110 |
| distorted | gridpin | 2785 | 2665 | 120 | 1035 | 1563 | 1903 | 2004 |
| distorted | nominatim | 2785 | 1493 | 1292 | 602 | 910 | 1109 | 1185 |
| distorted | photon | 2785 | 2453 | 332 | 827 | 1259 | 1535 | 1652 |
| tafl | gridpin | 1000 | 810 | 190 | 186 | 395 | 625 | 701 |
| tafl | nominatim | 1000 | 605 | 395 | 131 | 252 | 425 | 537 |
| tafl | photon | 1000 | 806 | 194 | 204 | 393 | 607 | 696 |

Exact paired two-sided McNemar tests at ≤150 m:

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 396 | 383 | 1,210 | 796 | 0.667263 | level |
| clean | Photon | 351 | 391 | 1,255 | 788 | 0.152171 | level |
| distorted | Nominatim | 871 | 218 | 692 | 1,004 | 7.38029e-93 | GridPin ahead |
| distorted | Photon | 628 | 324 | 935 | 898 | 3.94071e-23 | GridPin ahead |
| tafl | Nominatim | 202 | 59 | 193 | 546 | 1.70685e-19 | GridPin ahead |
| tafl | Photon | 122 | 120 | 273 | 485 | 0.948763 | level |

Services: public Nominatim and public Photon, answers collected 2026-10-28 and retained; no new competitor
requests were made for the GridPin build measured on 2026-10-30. Top-1 great-circle distance to independent
truth, computed with `wikidata4_regress.py`.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary (the engine of release v0.14.0; counted again on 2026-12-27) | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Measured sheet = release `canada.bin` v0.6.0 | `234515843c54b6c4feb93ab83c7b023a3e14beec8357c6d570eeed0f66f35400` |
| clean queries | `401609e84a568e00bd430f2491431d414635988c54b6191df5242d54b7a8be40` |
| clean truth | `3ff8483c360b597a95b2da76cc29d22311f99bc6b6c2e550b8ee06f92c1e0153` |
| clean gridpin raw | `f893467eefd9d51ea43d2bcaa0e14436027c02b1e003308166a8e9b23882cac4` |
| clean nominatim raw | `222b8a48d3e87f406e0e9b1764e6c79339c7da358d673fba6a111561f8c39477` |
| clean photon raw | `8609334d60f7cc673d83dde7898f59bccdd46551dea57609439cf9306ffa5568` |
| distorted queries | `e705a0f57d7423c49c7f66fd4fa06ea5083c744fedae226be46c7ece60557434` |
| distorted truth | `c06654e2f12da2f88fd1ea6e0e3e3f9c5a485c9f5e6922ff8a0469c0d01e41bb` |
| distorted gridpin raw | `0b0af645ed6972a4c9d2dd4b78bd7038410e5b1f0cef7cf656fec5e704d82437` |
| distorted nominatim raw | `ea8dc780de77735515532febb8cfd0cc4c110a085341d844e9958fd914766afb` |
| distorted photon raw | `eb8517e1452087ea4b622d4b6a558fc4edfb0732731a912f27202ba88af54015` |
| tafl queries | `f913520c7f93508606b9974a7a9fb6bd40209264ff4a570f111aa8a5c5127262` |
| tafl truth | `b0e00a314851314ef31720e380025a1dff06e6df9bd4c6aaa1dcbb188d78b605` |
| tafl gridpin raw | `80e171c4f0fe061d99c4a04cae20c0c23a42149b5e0117ef0fd6e8b38edb9517` |
| tafl nominatim raw | `33100eeed662f19d33b24981f371993d823cd9bb60faa2befc4ebd374c7bed1c` |
| tafl photon raw | `2ba010a9bfd13122223d09c2c79d5fd074955f47c9ed686e4ea4c76fdf1e35f3` |

</details>

## Mexico · 2026-11-04 · 3 sets

**What we tested.** Three retained sets with known coordinates: 2,000 clean addresses from two independent sources
(909 places from Wikidata and 1,091 health facilities from the CLUES register of the Secretaría de Salud), the same
2,000 mechanically distorted, and 1,000 cultural venues from the Sistema de Información Cultural (Secretaría de
Cultura), addresses as the venues write them. Rows whose point lies outside Mexico were removed before selection.
These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin 24.10% leads Photon 13.80% and Nominatim 7.65%, beyond chance.
Cultural venues: GridPin 28.00% leads Photon 17.30% and Nominatim 10.20%, beyond chance. Clean addresses: on clean
Mexican addresses GridPin leads (29.4% vs Photon 15.9%, Nominatim 10.1%); the set has 2,000 rows, so the margin of error
is about ±2 points. The address layer was surveyed in 2009–2010, so newer addresses are missing from it. One
nationwide sheet; answers carry the postal code where the source has one.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1247 | 753 | 437 | 588 | 853 | 1014 |
| clean | nominatim | 2000 | 668 | 1332 | 110 | 202 | 416 | 462 |
| clean | photon | 2000 | 1046 | 954 | 186 | 318 | 697 | 818 |
| distorted | gridpin | 2000 | 1079 | 921 | 357 | 483 | 679 | 815 |
| distorted | nominatim | 2000 | 487 | 1513 | 84 | 153 | 302 | 340 |
| distorted | photon | 2000 | 1026 | 974 | 154 | 276 | 631 | 757 |
| sic | gridpin | 1000 | 616 | 384 | 200 | 280 | 422 | 533 |
| sic | nominatim | 1000 | 202 | 798 | 62 | 102 | 164 | 188 |
| sic | photon | 1000 | 406 | 594 | 102 | 173 | 324 | 370 |

Exact paired two-sided McNemar tests at ≤150 m:

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 474 | 88 | 114 | 1,324 | 6.22989e-65 | GridPin ahead |
| clean | Photon | 434 | 164 | 154 | 1,248 | 4.11653e-29 | GridPin ahead |
| distorted | Nominatim | 413 | 83 | 70 | 1,434 | 1.13679e-53 | GridPin ahead |
| distorted | Photon | 386 | 179 | 97 | 1,338 | 1.84993e-18 | GridPin ahead |
| sic | Nominatim | 216 | 38 | 64 | 682 | 2.09717e-31 | GridPin ahead |
| sic | Photon | 200 | 93 | 80 | 627 | 3.80807e-10 | GridPin ahead |

Services: public Nominatim and public Photon; answers for the clean and distorted sets collected 2026-11-04, for
cultural venues 2026-10-31; all retained. Top-1 great-circle distance to independent truth, computed with
`wikidata4_regress.py`.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `09238e49275faf57e57790a77c10f5426bbef709c7b3893278194edb21483a03` |
| Release sheet `mexico.bin` (v0.7.0), clean and distorted sets | `6cc9e627bf84cf1126a5d31b71c14504cbbbf56eb5b1835731d85fc2a2ef454c` |
| Sheet `mx.bin` before the metadata-only repack, cultural venues | `c87ba719919e37ed80f8a9166d1b13f5e4be7e8a3ed272c923bc3bf653826110` |
| clean queries | `a0a3b182411f5b413d035e08b78472e2639b9e02f1cf3c7a43fb66a1fcaab443` |
| clean truth | `350a0cd4eb5daf2968fbcf59c12ecb6785622815c4d92f2e6ca8298f682a7f1c` |
| clean gridpin raw | `96efa22adca3dec94533ee7e26d96ee4d1c8e1a0ef37716ddb068098f182b444` |
| clean nominatim raw | `a307fbfabac5be3c8e923159ec454cb23807ae9ae1199030cdcbe43eba47c571` |
| clean photon raw | `6e1377083fa8ad97a1d6b5ffe8b28a2d1bb5d07ab6ee7116a077e9a8de433a27` |
| distorted queries | `563e57aef3a6297116a6f4dfa779603045c6e388eac57bc3e59cfceec71c0aef` |
| distorted truth | `0d770b0089961a5c4564f999b42a3b1405f90ee36905eebcea98a4b1953567d6` |
| distorted gridpin raw | `2b2af02cd9dd75d16ab90c2ead5f3094cb39fb74c72591ee345000b0549bc0fc` |
| distorted nominatim raw | `8b5f9825cd10ff3321ade1aeddad627390e6d32bf4723ce9419aa9081823308e` |
| distorted photon raw | `cb747241c64e9d7c4c295d1d96f694c0c2e7204092941a718f35114c7125d59d` |
| sic queries | `c6b28ada653559a10c756971d48460c1c72a48661aab83a85fc0fca3c2f3a8e7` |
| sic truth | `e5a70f5fc35fd8e3bfdba0208527821e40cf0ea0309a7a22c6f5e39232ba03ec` |
| sic gridpin raw | `91b222dd23fb366ae22ae5ae250009f50c32d03f35893a1c24214703e5093bb2` |
| sic nominatim raw | `6f7e368f7ad30d950b88852fa0459391333a986b1ebfaa0a31e4c549efaf0407` |
| sic photon raw | `dd05add51b6f8609201df174155812554e44fed6333e1194fa9707bbc1a34ffe` |

</details>

## Australia · 2026-11-05 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (1,327 regular polling places of the 2025 federal election from the Australian Electoral Commission, 673 places from Wikidata), the same 2,000 with one mechanical distortion each, and 1,000 radio sites from the ACMA licence register, addresses as the licensees write them (New South Wales only). Wikidata rows whose coordinate cites a heritage register are excluded: those registers share their points with the address data. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (74.6% vs 50.6% and 42.2%), beyond chance. Radio sites: GridPin leads both (65.8% vs 25.2% and 13.0%), beyond chance. Clean addresses: GridPin leads both (75.0% vs 54.1% and 53.2%), on polling places 83.8% vs 59.0% and 59.6%, on Wikidata 57.7% vs 44.4% and 40.6%. Polling places are mostly schools and halls: the reference point is the building, the sheet's point is the address on the lot, so a correct answer can stand beyond 150 m. The AEC does not document how it places points; independence of the kept points was measured, not documented.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1990 | 10 | 858 | 1500 | 1859 | 1925 |
| clean | nominatim | 2000 | 1888 | 112 | 494 | 1064 | 1673 | 1824 |
| clean | photon | 2000 | 1889 | 111 | 525 | 1082 | 1668 | 1828 |
| distorted | gridpin | 2000 | 1987 | 13 | 854 | 1492 | 1851 | 1921 |
| distorted | nominatim | 2000 | 1544 | 456 | 373 | 845 | 1358 | 1498 |
| distorted | photon | 2000 | 1817 | 183 | 479 | 1012 | 1574 | 1740 |
| acma | gridpin | 1000 | 932 | 68 | 430 | 658 | 857 | 911 |
| acma | nominatim | 1000 | 230 | 770 | 74 | 130 | 205 | 226 |
| acma | photon | 1000 | 404 | 596 | 168 | 252 | 354 | 376 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 563 | 127 | 937 | 373 | 2.40014e-66 | GridPin ahead |
| clean | Photon | 553 | 135 | 947 | 365 | 6.8385e-61 | GridPin ahead |
| distorted | Nominatim | 738 | 91 | 754 | 417 | 1.08071e-126 | GridPin ahead |
| distorted | Photon | 615 | 135 | 877 | 373 | 5.71364e-74 | GridPin ahead |
| acma | Nominatim | 540 | 12 | 118 | 330 | 2.05511e-142 | GridPin ahead |
| acma | Photon | 441 | 35 | 217 | 307 | 1.55601e-90 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-11-04 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Radio sites: Based on Australian Communications and Media
Authority information.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `f2dea2f0b9dc124b9342cb7c404b932c607af92bd77059ce9addb582d9bc5926` |
| Release sheet `australia.bin` (v0.8.0) | `6f19f33536894ff5b0d3444cee6d47ccc57a77a5170a3bcb01244114e68b3867` |
| Sheet `au.bin` before the metadata-only repack, measured | `04690a2eacdafe663b949dc96f892d1694bf6942331a7199bd7119b9c1679bc5` |
| clean queries | `a53ec286352c31ef1c388cf6a2900df6d437dc66f6a51a3e9a0c2a5f1b852442` |
| clean truth | `03f85ca677c3d25e17fcff678b6696f82275fa53911b4f16ee409183d1c43177` |
| clean gridpin raw | `df952f11d23130723ebd9eb8879178646466e483a9070873fdc4860c8f33e8de` |
| clean nominatim raw | `699eca36b02113a4d9b0ff605a151bc47d85f39acbbd24b168c2f1f96e6919a1` |
| clean photon raw | `0bdd3eacf37d33754249286781ca77be642ff0cf0e1252e6620dc84954dd1b67` |
| distorted queries | `537e49c3c3d703c3bf9dc3d90f52812d20ac14698b247897cdb97eb943e2d547` |
| distorted truth | `afbdc21f7839dfb0d51f8e1286e4c27575e4a05f74263ebf2aaf81800bdc2b14` |
| distorted gridpin raw | `77d538afd1f1f0fa0845b2a7899f7944f34f1486f36b4f6ab44fcdfd760111b7` |
| distorted nominatim raw | `9c7029b36fc0824594a6da82291a6d064fc8138c0adb5dfb8e2da48a6a28abf4` |
| distorted photon raw | `3cef0ab1bd427fdda2d221a903b1bbb77df71c67a6a7cc89987ddf68b9db059b` |
| acma queries | `53a548e8b634b90d2b5106797abf38560eddcc29adf62f7e348a7f5727813217` |
| acma truth | `4719fda3201e3aa19376c94c6be04bb120e66b8bbe5a684aa4a21f9444980f45` |
| acma gridpin raw | `05713c08f281fd6fa1f4edbc98cb32331fca15b3f035f5b42995e93d03488d41` |
| acma nominatim raw | `a59b4aa49ae4be830ae84033de7720766e9219e1ddbfb2b269e02eb2b8cf5112` |
| acma photon raw | `5509c3bd20eece12d3331111332ee72c2151ffc447abc5138107b84b736009b8` |

</details>

## New Zealand · 2026-11-19 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (623 places from Wikidata and 1,377 schools: the address from the Ministry of Education directory, the point at the centre of the school site in LINZ NZ Facilities, sites up to 4 ha), the same 2,000 with one mechanical distortion each, and 1,000 polling places of the 2023 General Election, addresses as the Electoral Commission wrote them (the hall name, a note, the suburb; no town, no postcode). These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (84.0% vs 79.4% and 59.5%), beyond chance. Polling places: GridPin leads both (88.8% vs 70.2% and 25.6%), beyond chance. Clean addresses: GridPin is ahead of Nominatim beyond chance and level with Photon (85.7% vs 84.3% and 75.8%; the difference from Photon is not significant); on Wikidata places 70.3% vs 68.2% and 58.9%, on schools 92.7% vs 91.6% and 83.5%. The reference point of a school or a hall is the building or the centre of the site, often away from the address point, so a right answer can stand beyond 150 m.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1985 | 15 | 643 | 1714 | 1892 | 1944 |
| clean | nominatim | 2000 | 1731 | 269 | 1089 | 1517 | 1660 | 1719 |
| clean | photon | 2000 | 1946 | 54 | 1061 | 1687 | 1857 | 1915 |
| distorted | gridpin | 2000 | 1966 | 34 | 635 | 1681 | 1861 | 1915 |
| distorted | nominatim | 2000 | 1483 | 517 | 833 | 1189 | 1387 | 1465 |
| distorted | photon | 2000 | 1908 | 92 | 989 | 1588 | 1772 | 1855 |
| polling | gridpin | 1000 | 973 | 27 | 601 | 888 | 945 | 962 |
| polling | nominatim | 1000 | 266 | 734 | 132 | 256 | 265 | 265 |
| polling | photon | 1000 | 756 | 244 | 395 | 702 | 741 | 747 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 275 | 78 | 1,439 | 208 | 7.14162e-27 | GridPin ahead |
| clean | Photon | 132 | 105 | 1,582 | 181 | 0.0910311 | no clear difference |
| distorted | Nominatim | 565 | 73 | 1,116 | 246 | 3.50347e-95 | GridPin ahead |
| distorted | Photon | 216 | 123 | 1,465 | 196 | 4.98192e-07 | GridPin ahead |
| polling | Nominatim | 654 | 22 | 234 | 90 | 7.54436e-163 | GridPin ahead |
| polling | Photon | 237 | 51 | 651 | 61 | 7.95582e-30 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-11-17 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Polling places: Electoral Commission New Zealand, 2023 General Election statistics, Voting Place Geographic Coordinates (archived copy of 2026-01-30); the file carries no open licence, so only counts are published. Schools: Ministry of Education school directory and LINZ NZ Facilities (CC BY 4.0).

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `c39ba3edb42b247e2b82b81b94eda6c14b43b2e2df22d6efd5be7f7d5560aba7` |
| Sheet `nz.bin`, measured | `f95fc5b2a28edd09f5ae5c671998d45e0a733e411275fbe20aedf1a4c20cd0d9` |
| clean queries | `182f1ddff21b2f1fbaccaebb589cbcca1dde7691436f689146608bd7d9fb71be` |
| clean truth | `7f7c9560d0d25023e352ba60727b85243784c8caaddee39f458d8857605ebaff` |
| clean gridpin raw | `3345eacc892170d2d6fad55800e72b8894ddc4c0e2ef68102edde52c1ee22d42` |
| clean nominatim raw | `8ea4ca6c5f8e92f7d5c614c183e892894278b38a573926f876cc7a4045c284e5` |
| clean photon raw | `b8ffab53a3ddaec395157b71835499e176819761c5f0a07c8ea8e55b148c8c17` |
| distorted queries | `165fd74cd1f457d4e5059cbb4e5b876c3cfc9a2a60a64947a33f806df85c0861` |
| distorted truth | `14c29ca2c2952fdf6404723ddd67b56f3d552d714fb6abae675014c338d8a409` |
| distorted gridpin raw | `fa10faa97db6f5639e9bf5d92799045b4b7b68d310a9a30d2527e276dbabe78d` |
| distorted nominatim raw | `552b2554b3defa210f0b3aea1b3d2a317ff46bbb6e8385cb31c5291c36264d40` |
| distorted photon raw | `a58635b7ee84a1939e8ef5df1febd9ee42247451bbba203fa45ee8c4fd7c390b` |
| polling queries | `cf33456c5c852a1055fc1ee21aea8519fc96b5309f426ba4456e9b35335fb6ff` |
| polling truth | `da89ee04994c40579d41c0b3cfd4398130e5e01bf66d4fe7c30d51f9eeecf409` |
| polling gridpin raw | `124a258c9632acbd410f18e08286e4ba5b417ae1e9866a226fe23d6d444ef54f` |
| polling nominatim raw | `169e9ab0de3cae93b9f17a215d6d1a94840f21dc9461437cf6d78cc20b8706d6` |
| polling photon raw | `007a93ee8316d40cada182cf8559108070406d55b3479f86980085ea086b2706` |

</details>

## Poland · 2026-11-15 · 3 sets

**What we tested.** Three sets with known coordinates: 3,104 clean addresses of places from Wikidata (mostly monuments: 1,531 points from Wiki Loves Monuments, 848 imported from the Polish Wikipedia, 475 citing zabytek.pl), the same 3,104 with one mechanical distortion each, and 1,000 base-station sites from the UKE permit lists, addresses as the operators write them. Three Wikidata rows that lie outside Poland are excluded. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (44.3% vs 37.0% and 14.7%), beyond chance. Base-station sites: GridPin leads both (67.5% vs 44.7% and 31.0%), beyond chance. Clean addresses: GridPin leads both (47.7% vs 42.9% and 27.6%); on Wiki Loves Monuments points 41.1% vs 33.2% and 31.1%, on the Polish Wikipedia 63.0% vs 60.1% and 21.7%, on zabytek.pl 31.6% vs 32.0% and 23.8% (even with Photon on zabytek.pl). The reference point of a monument is the building, often away from the address point, and many queries give only a street and a number with no town, so a right answer can stand beyond 150 m.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 3104 | 2956 | 148 | 1237 | 1482 | 1616 | 1651 |
| clean | nominatim | 3104 | 2273 | 831 | 712 | 857 | 943 | 970 |
| clean | photon | 3104 | 3016 | 88 | 1071 | 1332 | 1503 | 1550 |
| distorted | gridpin | 3104 | 2882 | 222 | 1148 | 1374 | 1503 | 1534 |
| distorted | nominatim | 3104 | 1453 | 1651 | 361 | 456 | 538 | 568 |
| distorted | photon | 3104 | 2914 | 190 | 922 | 1148 | 1312 | 1367 |
| uke | gridpin | 1000 | 980 | 20 | 394 | 675 | 875 | 921 |
| uke | nominatim | 1000 | 478 | 522 | 209 | 310 | 420 | 456 |
| uke | photon | 1000 | 781 | 219 | 291 | 447 | 588 | 627 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 785 | 160 | 697 | 1,462 | 1.30737e-99 | GridPin ahead |
| clean | Photon | 418 | 268 | 1,064 | 1,354 | 1.12381e-08 | GridPin ahead |
| distorted | Nominatim | 984 | 66 | 390 | 1,664 | 1.01389e-210 | GridPin ahead |
| distorted | Photon | 463 | 237 | 911 | 1,493 | 9.54992e-18 | GridPin ahead |
| uke | Nominatim | 390 | 25 | 285 | 300 | 2.20006e-85 | GridPin ahead |
| uke | Photon | 262 | 34 | 413 | 291 | 8.98813e-45 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-11-13 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Base-station sites: based on data of Urząd Komunikacji Elektronicznej (UKE), permit lists as of 2026-10-26, retrieved 2026-11-13, processed by GridPin (sites selected, coordinates converted to decimal degrees, query assembled).

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `50d36517f0835fd79e378b589b9dc58b11be08fc2b410fe4e37a2732097aa966` |
| Sheet `pl.bin`, measured | `3b11285aaddfff0c3f6b9ef52bab24bf0a8e1d8a9cdbd72a30c868d7b444457e` |
| clean queries | `33629b4e0da3845c2db5835ed73bc96f01925e288b9a9dd55c7ae991fc7e24ef` |
| clean truth | `864e19a90fd13d9e8193a2c23c7b15f1641598dd67e482a4de8c7145256ff398` |
| clean gridpin raw | `7fe24c6fc245036b62ec7dc88c2c3f7fed34821d1dfe0bafadab8c9929cfa262` |
| clean nominatim raw | `1c53b8bf679c029bc6b0d568e1233417e91d8983a978d910231f234652112e74` |
| clean photon raw | `7d4a2e6e858d4faacc5ce736e9aa4ea9c66bb06ded85c4b8d435becdb8bc6cf8` |
| distorted queries | `2f36f93e6d7c76df91d43a2be82551611291375a3b6faa5fe9767b68d4f5e0e3` |
| distorted truth | `1d9616d548846bea23d4fea3fcc0a8f544f50fe168c1f1e5a78fbc711d912146` |
| distorted gridpin raw | `2f4d8acf8d0d52424202d56ace14b816515949415552692de65c8fb1c33990cc` |
| distorted nominatim raw | `4b2222b5d2aa582b3afc363dcb15da2380eed3abea2269805d5629602d8c9fa9` |
| distorted photon raw | `e0a7fe19ed92394992830271b8f30ae26bba6c72558543a192938863cd2a984d` |
| uke queries | `366e0ee5acc17217422bf505efe2c95e158b7325d62fc3efe49437bb61e4dd94` |
| uke truth | `2b98daf40e9270229e47469227671ac4f420a392aa058ef4f760001d23f5f43f` |
| uke gridpin raw | `3b2573717ca5f98175dddd134213e02836e75efd24fa8dbc2c4184d11861ad69` |
| uke nominatim raw | `02f2d58d672b20d76bca1368364796cb0a80e5431888e4ec48808460954898c7` |
| uke photon raw | `3caa8c697cb3be82c5509d9946ddba7f5a6bbadb88fef86d70c3182164cd741f` |

</details>

## Belgium · 2026-11-29 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (1,623 postal points of bpost — post boxes, parcel lockers, post offices and post points, the address and the point from the register of postal points of the regulator BIPT — and 377 places from Wikidata), the same 2,000 with one mechanical distortion each, and 1,000 sites as their operators recorded them: 500 antenna sites (Departement Omgeving for Flanders, Service public de Wallonie for Wallonia), 300 Cambio car-sharing stations and 200 parcel pickup points of the BIPT register. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (91.5% vs 79.2% and 53.5%), beyond chance. Sites as recorded: GridPin leads both (87.1% vs 80.5% and 72.2%), beyond chance. Clean addresses: GridPin leads both (91.8% vs 88.2% and 85.4%), beyond chance; on postal points 97.1% vs 91.6% and 90.6%, on Wikidata places 68.7% vs 73.7% and 62.9% (Photon is higher there). The point of a post box is the box on the pavement and the point of an antenna site is the mast or the roof, often away from the address point, so a right answer can stand beyond 150 m.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1971 | 29 | 1608 | 1835 | 1890 | 1899 |
| clean | nominatim | 2000 | 1939 | 61 | 1470 | 1708 | 1825 | 1858 |
| clean | photon | 2000 | 1982 | 18 | 1521 | 1765 | 1882 | 1920 |
| distorted | gridpin | 2000 | 1965 | 35 | 1601 | 1829 | 1879 | 1891 |
| distorted | nominatim | 2000 | 1211 | 789 | 917 | 1069 | 1148 | 1174 |
| distorted | photon | 2000 | 1857 | 143 | 1352 | 1585 | 1708 | 1766 |
| recorded | gridpin | 1000 | 968 | 32 | 659 | 871 | 947 | 962 |
| recorded | nominatim | 1000 | 881 | 119 | 527 | 722 | 842 | 868 |
| recorded | photon | 1000 | 977 | 23 | 584 | 805 | 933 | 969 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 173 | 46 | 1,662 | 119 | 1.64301e-18 | GridPin ahead |
| clean | Photon | 135 | 65 | 1,700 | 100 | 8.32791e-07 | GridPin ahead |
| distorted | Nominatim | 785 | 25 | 1,044 | 146 | 6.9141e-197 | GridPin ahead |
| distorted | Photon | 298 | 54 | 1,531 | 117 | 5.1525e-42 | GridPin ahead |
| recorded | Nominatim | 167 | 18 | 704 | 111 | 1.95437e-31 | GridPin ahead |
| recorded | Photon | 96 | 30 | 775 | 99 | 3.04463e-09 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-11-27 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Postal points and pickup points: BIPT, register of postal points (geo.bipt-data.be). Antenna sites: Departement Omgeving (Flanders) and Service public de Wallonie. Stations: Cambio. Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Sheet `be.bin`, measured | `5457fa289ee9d0918ba7786ca635db3123e0be2290d1f83aa35cdf57d3e7bab5` |
| clean queries | `da7c233715e13f5c8e627c4d23f762cb5aefcc8696c2c419ea145318d1f97f65` |
| clean truth | `2b4ca5e537fb3a1c1dfa49f5b4ef9412b63cf8bdfdce30d81ae78639d32930f7` |
| clean gridpin raw | `748e374c336115238fbf5d72728da5ab7b7e866edebd369239fd58d0b0b88a7d` |
| clean nominatim raw | `f401c6069d0902c312d0c6073ea85680055f8fcd06c3d93c9dc824be9849d6f7` |
| clean photon raw | `9af1f699e10c1f027218c8cbe76dfae360ca2bbb4faf5c5c1d301bd004038c5d` |
| distorted queries | `452fc0dda3a342b0bcbe838fc89570f3ddc79136f17ab22752e330c0e477fbc8` |
| distorted truth | `14ddda351030892e4c8b460eb5d413fa684d6811a11ea6a34322059fc18a6d6b` |
| distorted gridpin raw | `3c30d3fe09c4ef04663e9b03c3483b65a0ca117c9710c881855ebb35562ac157` |
| distorted nominatim raw | `1cfe0908449290af03964236919a84220eb9a3c5aff94057ad613b8e58d66e4d` |
| distorted photon raw | `2dc893d1ba25c819aa40ce171ddd81640d4efa5c014693f3421b62efa667f347` |
| recorded queries | `989b5bbc87eb04eb365b4bed22da64d0676501663ccd0306fef135bf5675e7cc` |
| recorded truth | `6dbeed3a9767043e70cb190e6a37aa43f71ff5e71fb8291f4aa7482ef5a19b13` |
| recorded gridpin raw | `3db172f6f8608b75b6d19e5c6d48e2019e9ac30bcc909b4206e965f6134924eb` |
| recorded nominatim raw | `17017ab3cd8b66e03805ac906338177c72167209476b455d9e42bb22650f44b8` |
| recorded photon raw | `fd452b48ad01fd6fffa71317f4a46abbbc19942b1491b6e1d2105307f3f6bde6` |

</details>

## Czechia · 2026-12-05 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (1,074 public charging stations — the address and the GPS point the operator declared in the list of the Ministry of Industry and Trade — and 926 places from Wikidata), the same 2,000 with one mechanical distortion each, and 1,000 sites as their operators recorded them: 606 charging stations of the same list and 394 shops as the chains publish them (PENNY, BILLA, Shell and dm drogerie markt). These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (79.5% vs 75.2% and 54.9%), beyond chance. Sites as recorded: GridPin is level with Photon and ahead of Nominatim beyond chance (66.9% vs 65.9% and 61.1%). Clean addresses: GridPin leads both (82.0% vs 80.3% and 70.8%), beyond chance; on charging stations 85.5% vs 84.9% and 74.8%, on Wikidata places 78.0% vs 75.1% and 66.3%. The point of a charging station is the parking space by the charger and the point of a shop is where the chain puts it on its map, often away from the address point, so a right answer can stand beyond 150 m.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1949 | 51 | 1217 | 1640 | 1774 | 1849 |
| clean | nominatim | 2000 | 1668 | 332 | 1020 | 1417 | 1545 | 1588 |
| clean | photon | 2000 | 1892 | 108 | 1176 | 1607 | 1748 | 1800 |
| distorted | gridpin | 2000 | 1913 | 87 | 1169 | 1590 | 1727 | 1798 |
| distorted | nominatim | 2000 | 1288 | 712 | 759 | 1097 | 1202 | 1242 |
| distorted | photon | 2000 | 1856 | 144 | 1078 | 1504 | 1663 | 1725 |
| recorded | gridpin | 1000 | 991 | 9 | 424 | 669 | 910 | 974 |
| recorded | nominatim | 1000 | 872 | 128 | 403 | 611 | 816 | 868 |
| recorded | photon | 1000 | 966 | 34 | 441 | 659 | 896 | 957 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 277 | 54 | 1,363 | 306 | 2.97135e-37 | GridPin ahead |
| clean | Photon | 118 | 85 | 1,522 | 275 | 0.0244668 | GridPin ahead |
| distorted | Nominatim | 547 | 54 | 1,043 | 356 | 1.13936e-103 | GridPin ahead |
| distorted | Photon | 188 | 102 | 1,402 | 308 | 4.98771e-07 | GridPin ahead |
| recorded | Nominatim | 112 | 54 | 557 | 277 | 7.92591e-06 | GridPin ahead |
| recorded | Photon | 85 | 75 | 584 | 256 | 0.476882 | no clear difference |

Services: public Nominatim and public Photon; answers collected 2026-12-03 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Charging stations: Ministry of Industry and Trade, list of public charging stations (mpo.gov.cz). Shops: the store pages of PENNY, BILLA, Shell and dm drogerie markt. Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Sheet `cz.bin`, measured | `ca38e157a3ef9cc5a7886170f4ed0e577f1d2fb8f225c01f41537ef857ba56e8` |
| clean queries | `d106cdcd682ebb62bada104a3e8c753d1fec29e44c5b6624bf69dd211059a2b0` |
| clean truth | `417816125b126193cb1a99021a2e541e4f38d0aa9f480a160bd7f51fc8496c30` |
| clean gridpin raw | `81e61718ff2c4f4d1f1776681a3e489d246f894c0ea2c2f4f68c6cd3866b01d1` |
| clean nominatim raw | `163121145922c6d665ab3d9bf4b0d6862c6ac83a9c8fbd30a23492775ace038a` |
| clean photon raw | `14a45a114eeac6d9d09831e32cc9aa3d648dd59ab4deb92dc35a50526fa3a4bc` |
| distorted queries | `6a930b6cf87a6e55813721afadd9fe08cf1eaccadd8f91290a37360716b6afed` |
| distorted truth | `ad1cb78f8ad0d942daa7e645882638f380117870f88626ba832adbbd450d0fab` |
| distorted gridpin raw | `490bf5d3fe4560fe6892a94e468bb635fc12be20ffb684dd3e71044bd399676d` |
| distorted nominatim raw | `b0a72ba63682fff26f9cfdb9e8875be4d6425bad4f821c670f93bfa62bd061ef` |
| distorted photon raw | `39ab484e8149700bed2553976ed64ec65b8387017e1c19e7717c81205957cc4e` |
| recorded queries | `0b003ad66cc3902292c531de9e41ba92f46de0b9fb0c1d8d31b61318df1feb99` |
| recorded truth | `a444f6c50ca0c81b86fd8373bfdb12a4a99443d5750b8390c077d543a5265edb` |
| recorded gridpin raw | `118038c16e336c209884547c21c0dd87e942835f64d3e22b8bf55270d7bc67c7` |
| recorded nominatim raw | `2f3cf23dd49e7db246d84866c065b84d30d286f3efdd8d6f94e49c28f81d4707` |
| recorded photon raw | `eb9593708fab232e3769e36747ac7b6b45aee011823c8cea7c35584093692a85` |

</details>

## Portugal · 2026-12-14 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (874 courts, registries and notaries of the Ministry of Justice map, 758 citizen service desks as the state agency ARTE lists them, and 368 places from Wikidata), the same 2,000 with one mechanical distortion each, and 1,000 sites as their operators recorded them: 400 fuel stations of the DGEG list, 400 Mobi.E charging sites and 200 InPost parcel lockers. GridPin answered with the address file and its place names file (the --poi option). These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (43.6% vs 27.9% and 15.2%), beyond chance. Sites as recorded: GridPin is level with Photon and ahead of Nominatim beyond chance (38.3% vs 36.3% and 25.4%). Clean addresses: GridPin leads both (47.4% vs 32.5% and 21.1%), beyond chance; on justice services 44.6% vs 27.9% and 18.6%, on citizen desks 56.5% vs 34.7% and 18.5%, on Wikidata places 34.5% vs 38.6% and 32.1% (Photon is higher there). The address data are the residential addresses of 2017, so a court or a fuel station often stands at a number the file does not hold, and the answer is the nearest house of the street. The point of a station or a charger is the pump or the parking space, so a right answer can stand beyond 150 m.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1772 | 228 | 528 | 947 | 1417 | 1528 |
| clean | nominatim | 2000 | 880 | 1120 | 247 | 421 | 614 | 661 |
| clean | photon | 2000 | 1258 | 742 | 395 | 649 | 978 | 1049 |
| distorted | gridpin | 2000 | 1710 | 290 | 494 | 873 | 1302 | 1414 |
| distorted | nominatim | 2000 | 645 | 1355 | 179 | 304 | 444 | 481 |
| distorted | photon | 2000 | 1215 | 785 | 338 | 559 | 846 | 917 |
| recorded | gridpin | 1000 | 839 | 161 | 212 | 383 | 693 | 791 |
| recorded | nominatim | 1000 | 524 | 476 | 123 | 254 | 460 | 503 |
| recorded | photon | 1000 | 686 | 314 | 172 | 363 | 623 | 666 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 649 | 123 | 298 | 930 | 4.22191e-87 | GridPin ahead |
| clean | Photon | 496 | 198 | 451 | 855 | 2.16644e-30 | GridPin ahead |
| distorted | Nominatim | 664 | 95 | 209 | 1,032 | 6.71311e-106 | GridPin ahead |
| distorted | Photon | 508 | 194 | 365 | 933 | 2.683e-33 | GridPin ahead |
| recorded | Nominatim | 218 | 89 | 165 | 528 | 1.20396e-13 | GridPin ahead |
| recorded | Photon | 166 | 146 | 217 | 471 | 0.282058 | no clear difference |

Services: public Nominatim and public Photon; answers collected 2026-12-09 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Courts and registries: Ministry of Justice (DGPJ), map of justice services. Citizen desks: ARTE. Fuel stations: DGEG. Chargers: Mobi.E. Lockers: InPost. Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Sheet `pt.bin`, measured | `7ee5d8e52c8fc70e66dc166fcfea503769e1abe3d31906f59e1cf568bffb4412` |
| Place names `pt_poi.bin`, measured | `6fcc30d1e730f90d1a8f8260c7319194ebe8736fab102d873081740c0ba81228` |
| clean queries | `ac6d955d5b355f84d9f941953bf59799f194a3661ca59e05872c87a705e5722f` |
| clean truth | `cb569554377bdd0bd5a07af9e38dacaa93e148e46830fef2b0e79fcdf545c54b` |
| clean gridpin raw | `fb138f1d9c0a733293ef980e9a3bbbd1946cef775b59312c41c07b5d11433978` |
| clean nominatim raw | `3ea1d8c9a2a1bcddfa6842615010a3c1cf0c9d603b95004a7ee4652a8f3a5960` |
| clean photon raw | `e2b89efd0074b69fd03ffda9e1ea83e686045f73af4a20d28a451ee53d90604b` |
| distorted queries | `6592edf08c470e77c9d2c6149514e71427b34214dc323f221587ab377c8459b0` |
| distorted truth | `9504bc697198a773eca09668933ec8b272e7a13f33014f51efc43e45d3f2627f` |
| distorted gridpin raw | `0d1a44efb1a60b839cb5c7f419eda6b6e77001f5c35033aaa35dcc191156e630` |
| distorted nominatim raw | `c8f433778d98218cc4287eb6a2854499d88ab20eacf3727b6b5aef1ca0fff5a4` |
| distorted photon raw | `dcbb457fad1d377acc43bc37b28e672bcdf6567a6663891b28e9852422337b90` |
| recorded queries | `52d3ee4962093b0ae4075b98ea3ab28d4648ffd4f1bc0dc1bd273916ab433a0c` |
| recorded truth | `6bc2f6f47aea87f85833be2c350dc86bd67f21b18d2b90046d27e58c552db3f5` |
| recorded gridpin raw | `a52ef3686e38b2519ce6adc08f0d46cdb2a00362072a47e834b5fee996905a8b` |
| recorded nominatim raw | `06656e8edaa5894700f87eacb16c15ac493c201857ae9a45a94b729441d03257` |
| recorded photon raw | `d231491d74b05f4d85291cf05615d32438245d3ac7d55c1a4dbb6b3b9f8ebe1d` |

</details>

## Denmark · 2026-12-19 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses from Wikidata (buildings, schools, stations, churches, farms; a point copied from the address register was left out), the same 2,000 with one mechanical distortion each, and 1,000 fuel stations as their chains recorded them: 350 of Circle K, 325 of Uno-X and 325 of Q8. GridPin answered with the address file alone. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (93.8% vs 83.7% and 59.1%), beyond chance. Stations as recorded: GridPin leads both (96.6% vs 92.1% and 84.9%), beyond chance. Clean addresses: GridPin leads both (94.3% vs 91.7% and 84.0%), beyond chance. All three engines hold the houses of the same register, so on clean addresses the difference is small; it grows when the address is written badly. A clean address is missed mostly because the register has no house with that number near the point.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1993 | 7 | 1609 | 1886 | 1968 | 1980 |
| clean | nominatim | 2000 | 1803 | 197 | 1429 | 1680 | 1768 | 1792 |
| clean | photon | 2000 | 1983 | 17 | 1560 | 1834 | 1941 | 1967 |
| distorted | gridpin | 2000 | 1988 | 12 | 1600 | 1876 | 1958 | 1975 |
| distorted | nominatim | 2000 | 1280 | 720 | 1007 | 1183 | 1248 | 1269 |
| distorted | photon | 2000 | 1911 | 89 | 1423 | 1673 | 1808 | 1883 |
| recorded | gridpin | 1000 | 995 | 5 | 868 | 966 | 988 | 991 |
| recorded | nominatim | 1000 | 918 | 82 | 756 | 849 | 896 | 913 |
| recorded | photon | 1000 | 990 | 10 | 824 | 921 | 964 | 981 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 209 | 3 | 1,677 | 111 | 4.82587e-58 | GridPin ahead |
| clean | Photon | 56 | 4 | 1,830 | 110 | 9.0845e-13 | GridPin ahead |
| distorted | Nominatim | 696 | 3 | 1,180 | 121 | 4.3286e-203 | GridPin ahead |
| distorted | Photon | 212 | 9 | 1,664 | 115 | 1.82034e-51 | GridPin ahead |
| recorded | Nominatim | 119 | 2 | 847 | 32 | 5.5536e-33 | GridPin ahead |
| recorded | Photon | 49 | 4 | 917 | 30 | 7.05398e-11 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-12-18 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Clean addresses: Wikidata. Stations: the station finders of Circle K, Uno-X and Q8. Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Sheet `dk.bin`, measured | `5292c322b738702a26b3d9cdac4342dd3eae3dc853cc813afd2c6cbdd17da2bf` |
| clean queries | `9bc3ebef4164363b369c4092b3e423709a3c998e5193800ce6bdf680d79da3bd` |
| clean truth | `33a8be81136f3d6580dd42e69567ced6cf72823c3066bdbcc360fb26f3d27880` |
| clean gridpin raw | `989ef84a5fe0253e6021be46ad7d5872aa5959d5e03a33d86132069dd64cc5fa` |
| clean nominatim raw | `923e06930bd1268c8b6575b52204d7362cad98aa5fe9895175441ee9a33e84a9` |
| clean photon raw | `1b3609473c34e7e28204e687e5d9010f97cb69b560ac0ec241582fd6f659d7d4` |
| distorted queries | `39f2fe7e86953e10ba66a75c9d5506c0fbd9a9180d6bb7bf0364fcb02abc5573` |
| distorted truth | `e6e26b0efbad94d78ac45ce0843bd9b70d52a53b5b3f23073f7ee75e6f9e693d` |
| distorted gridpin raw | `690a084a9eed58b225282df88853626d60cda11c6c9cf3240a9ab5b9ebb8d085` |
| distorted nominatim raw | `1a58abc3156266fd27c7db3b13a28ccdf7d1800c94dbdcc826086ccfe96fd14f` |
| distorted photon raw | `b5e073a152113816f0a5eb28ed7719ab8c0a9093f085cf878ea41d2a26befdda` |
| recorded queries | `8092c169cbfee86582e413cee34b522e36f36151463a66bd6320e225723b980f` |
| recorded truth | `113ccc638e82b2db01d525aa319cc2b9e5d09e6bcca4b73bc2065c259424259d` |
| recorded gridpin raw | `28bb3da3db401a40a94f4c2b4b571795ad5b7d49344b58a19d37c3eef9ec79c8` |
| recorded nominatim raw | `e585e925fe756da587c313afe42704d4a94e44ae50dbff8ddb7910d2342d12e8` |
| recorded photon raw | `5fdb38f63048d7c9c3e11b1a6c8088ce1cbc9514f29b173e11a11dfa5d238b73` |

</details>

## Switzerland · 2026-12-23 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (Wikidata, the emergency meeting points of the Federal Office for Civil Protection, and schools whose point is the middle of the school site in swissNAMES3D; a point copied from the address register was left out), the same 2,000 with one mechanical distortion each, and 1,000 addresses as the source recorded them: 400 bike-sharing stations of velospot (a postcode and no town), 250 public places of Basel, 250 stands of the cargo bikes carvelo and 100 churches with an organ. GridPin answered with the address file alone. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (95.0% vs 92.0% and 83.9%), beyond chance. Addresses as recorded: GridPin leads both (96.5% vs 92.5% and 79.9%), beyond chance. Clean addresses: GridPin leads both (95.6% vs 93.5% and 90.7%), beyond chance. On clean addresses the three engines are close; the gap grows when the address is written badly or comes without a town. A clean address is missed mostly because the register has no house with that number near the point.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1989 | 11 | 1660 | 1912 | 1976 | 1986 |
| clean | nominatim | 2000 | 1919 | 81 | 1549 | 1814 | 1901 | 1914 |
| clean | photon | 2000 | 1990 | 10 | 1604 | 1870 | 1968 | 1987 |
| distorted | gridpin | 2000 | 1986 | 14 | 1649 | 1901 | 1966 | 1979 |
| distorted | nominatim | 2000 | 1775 | 225 | 1445 | 1678 | 1758 | 1771 |
| distorted | photon | 2000 | 1985 | 15 | 1573 | 1839 | 1956 | 1981 |
| recorded | gridpin | 1000 | 994 | 6 | 841 | 965 | 989 | 993 |
| recorded | nominatim | 1000 | 877 | 123 | 685 | 799 | 846 | 862 |
| recorded | photon | 1000 | 994 | 6 | 796 | 925 | 980 | 986 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 110 | 12 | 1,802 | 76 | 5.46732e-21 | GridPin ahead |
| clean | Photon | 62 | 20 | 1,850 | 68 | 3.71464e-06 | GridPin ahead |
| distorted | Nominatim | 236 | 13 | 1,665 | 86 | 3.86257e-54 | GridPin ahead |
| distorted | Photon | 90 | 28 | 1,811 | 71 | 8.91405e-09 | GridPin ahead |
| recorded | Nominatim | 172 | 6 | 793 | 29 | 2.19347e-43 | GridPin ahead |
| recorded | Photon | 53 | 13 | 912 | 22 | 7.23718e-07 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-12-23 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Clean addresses: Wikidata, the Federal Office for Civil Protection, the school lists of Bern and Basel-Landschaft with swissNAMES3D (swisstopo). As recorded: sharedmobility.ch (Swiss Federal Office of Energy), Geodaten Kanton Basel-Stadt (CC BY 4.0), Wikidata. Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Sheet `ch.bin`, measured | `6c4e826a341d575ea38e092a3d71cc2074133b5d755c008c2ea568cc56932295` |
| clean queries | `b1dc976a6596d4da66cd0ba80c0cbde07af6d47f743e805eba0fa59203e46d5b` |
| clean truth | `576c032ff6424ce276c728140755f7feec46b7ddf41181dc270753ba6b47e202` |
| clean gridpin raw | `01f36fcb7c0d59279ccfd188debc12e831f427dbb1280c54cca5b312ca287291` |
| clean nominatim raw | `7d518df6cf5c2ba55056180c934691ed8f40a377106b3f900b293df977cf1919` |
| clean photon raw | `62023f6cd15a28d9cecd0dd0561582e2650cae169ab1a94f4892b179b90119d3` |
| distorted queries | `2f4207e075f8ef528e51a365b60dd654a34d6eb199917798a4d9d35a5751941a` |
| distorted truth | `694cbd794a2e7371afa7db7572c2e2c19a60ed110b67013965f10e06d5b5dd94` |
| distorted gridpin raw | `b8c7e6daba121dd081f8b3aec27de82392126d2e52803675b1ccb57f0cdcc843` |
| distorted nominatim raw | `8cf22ba37164d052652539aecaaddf8f0fde0f5874b236526ed282d0cf3725fc` |
| distorted photon raw | `4d1487f1972e47d81614aff261ed33d839a5fda3ac4cf8cb49549be057262fc8` |
| recorded queries | `b2909c8618cbe74a19663ee5419bef13e1d499fd193c265fc3bed1668fcdedd9` |
| recorded truth | `8971d14cca9bc4aabc3f068b1915b546fda8094f126b303f1ff57a8293d4ade8` |
| recorded gridpin raw | `842968dd03372bd396ba3caef144468d7ab20cfbfc81c35eb50d1711835c438f` |
| recorded nominatim raw | `c95718caae9e2d33f02176fbdb228048c7d9a2ac16d093f989edef1dd892a6a4` |
| recorded photon raw | `1d1861764f169ae31111f93ceb91cdeb05707a2b1f323cb4a4c279059919ea63` |

</details>

## Norway · 2026-12-24 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (polling places of 2015 and 2017, churches and schools of Wikidata, and schools whose point comes from the place name register; points copied from the address register were left out), the same 2,000 with one mechanical distortion each, and 1,000 addresses as the source recorded them: 250 defibrillators of Rogaland, 241 city bike stations of Oslo, Bergen and Trondheim, 199 schools of Wikidata, 170 polling places, 139 stands of the shared cars of Hyre and one church. GridPin answered with the address file alone. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (94.6% vs 84.5% and 48.0%), beyond chance. Addresses as recorded: GridPin leads both (94.4% vs 91.2% and 80.3%), beyond chance. Clean addresses: GridPin leads both (95.0% vs 93.5% and 90.4%), beyond chance. A clean address is missed mostly because the register has no house with that number near the point: the point of the source stands at the building, and the register writes its address by another street or number.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1977 | 23 | 1616 | 1901 | 1955 | 1964 |
| clean | nominatim | 2000 | 1898 | 102 | 1526 | 1808 | 1873 | 1886 |
| clean | photon | 2000 | 1984 | 16 | 1583 | 1869 | 1948 | 1963 |
| distorted | gridpin | 2000 | 1973 | 27 | 1609 | 1892 | 1945 | 1960 |
| distorted | nominatim | 2000 | 1009 | 991 | 811 | 959 | 992 | 1002 |
| distorted | photon | 2000 | 1846 | 154 | 1422 | 1691 | 1797 | 1827 |
| recorded | gridpin | 1000 | 987 | 13 | 745 | 944 | 981 | 985 |
| recorded | nominatim | 1000 | 860 | 140 | 642 | 803 | 851 | 859 |
| recorded | photon | 1000 | 982 | 18 | 731 | 912 | 968 | 975 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 99 | 6 | 1,802 | 93 | 8.43528e-23 | GridPin ahead |
| clean | Photon | 39 | 7 | 1,862 | 92 | 1.83154e-06 | GridPin ahead |
| distorted | Nominatim | 938 | 5 | 954 | 103 | 1.66274e-271 | GridPin ahead |
| distorted | Photon | 211 | 10 | 1,681 | 98 | 3.87891e-50 | GridPin ahead |
| recorded | Nominatim | 144 | 3 | 800 | 53 | 5.93639e-39 | GridPin ahead |
| recorded | Photon | 40 | 8 | 904 | 48 | 3.30527e-06 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-12-23 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Clean addresses: Valgdirektoratet (polling places, NLOD 2.0), Wikidata, the school register of Utdanningsdirektoratet with the place name register of Kartverket. As recorded: opencom.no (defibrillators of Rogaland), Entur (shared cars of Hyre), Oslo Bysykkel, Bergen Bysykkel and Trondheim Bysykkel, Valgdirektoratet, Wikidata. Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Sheet `no.bin`, measured | `268c75d499cc672fbc36cd839cd9befb24110dd3bffc8eee01dabf3fdf038f99` |
| clean queries | `9268fe4586bf6002c5ce385733b48cf294f00ace785613a2d234491ab16c56bc` |
| clean truth | `6af303c076fd7bc1d527fd2d2c748861641521841d0bc6478a7e87a036bac6c5` |
| clean gridpin raw | `6e4d73eae5a75377a940b8d446097c81aa453c24e68afec5ec84150977f9d1d2` |
| clean nominatim raw | `4d581ac769ec81e87d52b8fd9c51406eac3ad26b799b05a8584a2015dff05876` |
| clean photon raw | `c1f4276bd9f081e2772704816ada7ade035f0ccc9a4eb8b7735f884ede171526` |
| distorted queries | `37e3e6c1a1e1f92f461955f5db7f7d24978ddd1dcc219a5887f56192d310de0b` |
| distorted truth | `8e968efb7a80fd00b309900f606ec84233c93ba68dd8154f30da28c8d3c7a658` |
| distorted gridpin raw | `21dae2ef446a0dc47cbbe56d2fa311fb6b879a043b6b190e9dc0537b0d8ea903` |
| distorted nominatim raw | `f6805bc67caa16cb9957a80c29e01345ddd3a805a50c178722e49ca555a13848` |
| distorted photon raw | `b6aed3cfdace1e0ed24a644bc4309f2a880df55b766bc80533a958169834dcfc` |
| recorded queries | `6197ae6143cd388952373d9096d65c9bca3795f5ae06a082972856b9d87271e6` |
| recorded truth | `713f17a51fec9f0f9c74000329237cdebe9f5bd0aa322f29e6c7f3d6b48fb41d` |
| recorded gridpin raw | `be4270343ea45abb2a2efde7ebf3117eb776263dddd1f6997bdedddef24846c5` |
| recorded nominatim raw | `5a557d9695e050290343c05ba3c66ddae1a0869b3368e96e90875e21d65b3255` |
| recorded photon raw | `eed136d4c5951898289aa8e6a2a1540aa8d5ec983fc3fc0dee76d2399cccd283` |

</details>

## Finland · 2026-12-25 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses from Wikidata (museums, schools, churches, stations and other buildings, written as Wikidata has them, 901 of them without a postcode; a point copied from the register was left out), the same 2,000 with one mechanical distortion each, and 1,500 sports halls as the source recorded them: LIPAS, the national register of sports facilities, where the municipality sets the point on the map. GridPin answered with the address file alone. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (76.8% vs 56.1% and 46.5%), beyond chance. Addresses as recorded: GridPin leads both (91.5% vs 76.2% and 73.5%), beyond chance. Clean addresses: GridPin leads both (77.0% vs 67.6% and 63.7%), beyond chance. Finnish addresses are written with a stairway letter and an apartment after the number, a street in one word or two, a Finnish or a Swedish name; the gap grows with each of these. A clean address is missed mostly because the register has no building with that number near the point, or because the line names no town and the street has namesakes.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1979 | 21 | 1071 | 1540 | 1761 | 1788 |
| clean | nominatim | 2000 | 1772 | 228 | 965 | 1274 | 1501 | 1561 |
| clean | photon | 2000 | 1868 | 132 | 1012 | 1352 | 1585 | 1636 |
| distorted | gridpin | 2000 | 1975 | 25 | 1067 | 1535 | 1755 | 1783 |
| distorted | nominatim | 2000 | 1370 | 630 | 656 | 929 | 1133 | 1190 |
| distorted | photon | 2000 | 1715 | 285 | 825 | 1123 | 1344 | 1397 |
| recorded | gridpin | 1500 | 1498 | 2 | 974 | 1372 | 1473 | 1492 |
| recorded | nominatim | 1500 | 1381 | 119 | 741 | 1103 | 1324 | 1376 |
| recorded | photon | 1500 | 1418 | 82 | 790 | 1143 | 1346 | 1403 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 377 | 111 | 1,163 | 349 | 6.60371e-35 | GridPin ahead |
| clean | Photon | 337 | 149 | 1,203 | 311 | 8.57295e-18 | GridPin ahead |
| distorted | Nominatim | 684 | 78 | 851 | 387 | 8.5971e-122 | GridPin ahead |
| distorted | Photon | 530 | 118 | 1,005 | 347 | 3.18412e-63 | GridPin ahead |
| recorded | Nominatim | 317 | 48 | 1,055 | 80 | 9.71601e-50 | GridPin ahead |
| recorded | Photon | 280 | 51 | 1,092 | 77 | 2.00476e-39 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-12-23 and 2026-12-24 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Clean addresses: Wikidata (CC0). As recorded: LIPAS, the sports facilities register of the University of Jyväskylä (CC BY 4.0). Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Sheet `fi.bin`, measured | `9f995217533b1846f8f8ef4f26c6a0ef9dc7932b1c404a4c1676b17ec0c03c1d` |
| clean queries | `ef32c8a81cb85a6cedb764c57d1ea62b978c240c4f77d50700e1642a1aef0d4d` |
| clean truth | `74108863b044678a0fddf402114a529038595fbd27943f37a6b1744f40188815` |
| clean gridpin raw | `e62dc42fe4a6b622355147db148bc425e5899ccc32ab36b7f2263f5e548ed05c` |
| clean nominatim raw | `e539aff3bff0715d6b8f2801e966954266a76d14b71e23744cf99446cf5c86ef` |
| clean photon raw | `cfd77b3c8244a21f711d4eeaa6ef16b8383fb45df3d7891fc785e0ea8aa062d7` |
| distorted queries | `e0f18ce91b45923f4ec6e5fb5500debf260893b08711843921aa2b28277c5dc5` |
| distorted truth | `84d93d30a71ccc054784a9c195a7e12049f24130eb85cd3b4a6802e006c97065` |
| distorted gridpin raw | `467d8f7261a4ad441d4ba0c05281adb36f59c98bba414c48eb20ca3543b82947` |
| distorted nominatim raw | `ab033cdeeb043d4a010dcb793327806d9b95bc732e34c1cf5db42d593eaffd4b` |
| distorted photon raw | `981b63c0501244f425fc12ae786c82b210d6f0897f07c781e183590fc574f73c` |
| recorded queries | `27dddddb677d066bfb79b52c655736049fc7358414e8269f3969893ef04ec4b7` |
| recorded truth | `82b739a4a227c98a036923ac7bae2600bd195a153483117fbe1a4b2d519f1f52` |
| recorded gridpin raw | `1998eaf036a732bafeff73da57e527244d5874b1d82af1744538f1fe5b3c1ed6` |
| recorded nominatim raw | `10968e1e83c46319df6a5dc8ca1048a2ec1888f422c045d99c1f2bd20c39495f` |
| recorded photon raw | `58ea9032b0a8d798d4108ee9c9604fca820747e54cc0d80e9a7f97d8bf37490c` |

</details>

## Austria · 2026-12-24 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (1,685 objects of Wikidata, mostly protected monuments, and 315 sports facilities of Salzburg state; monuments whose point came from a geocoder were left out, and with them four of nine states), the same 2,000 with one mechanical distortion each, and 1,000 addresses as the source recorded them: 299 charging stations of Wien Energie, 298 defibrillators of Linz and Vienna, 153 playgrounds of Lower Austria, 100 sports facilities of Salzburg and 150 works of art, hotels and car-sharing stands of Vienna. GridPin answered with the address file alone. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (96.5% vs 86.9% and 68.3%), beyond chance. Addresses as recorded: GridPin leads both (91.0% vs 80.9% and 45.4%), beyond chance. Clean addresses: GridPin leads both (96.6% vs 93.9% and 91.7%), beyond chance. On clean addresses the three engines are close; the gap grows when the address is written badly or the source writes it its own way. A clean address is missed mostly because the register has no house with that number near the point: the point of the source stands at the building, and the register writes its address by another street.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1974 | 26 | 1824 | 1932 | 1965 | 1973 |
| clean | nominatim | 2000 | 1975 | 25 | 1720 | 1834 | 1924 | 1972 |
| clean | photon | 2000 | 1996 | 4 | 1737 | 1878 | 1978 | 1994 |
| distorted | gridpin | 2000 | 1983 | 17 | 1822 | 1930 | 1968 | 1980 |
| distorted | nominatim | 2000 | 1479 | 521 | 1250 | 1366 | 1439 | 1474 |
| distorted | photon | 2000 | 1917 | 83 | 1586 | 1738 | 1869 | 1907 |
| recorded | gridpin | 1000 | 982 | 18 | 749 | 910 | 964 | 976 |
| recorded | nominatim | 1000 | 570 | 430 | 346 | 454 | 525 | 563 |
| recorded | photon | 1000 | 954 | 46 | 619 | 809 | 912 | 939 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 111 | 13 | 1,821 | 55 | 1.45753e-20 | GridPin ahead |
| clean | Photon | 68 | 14 | 1,864 | 54 | 1.13493e-09 | GridPin ahead |
| distorted | Nominatim | 576 | 12 | 1,354 | 58 | 6.42135e-153 | GridPin ahead |
| distorted | Photon | 207 | 15 | 1,723 | 55 | 2.36295e-44 | GridPin ahead |
| recorded | Nominatim | 468 | 12 | 442 | 78 | 1.78741e-121 | GridPin ahead |
| recorded | Photon | 121 | 20 | 789 | 70 | 8.25373e-19 | GridPin ahead |

Services: public Nominatim and public Photon; answers collected 2026-12-23 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Clean addresses: Wikidata with the monument lists of the Bundesdenkmalamt, and data.salzburg.gv.at (Land Salzburg). As recorded: data.wien.gv.at (City of Vienna and Wien Energie), data.linz.gv.at (City of Linz), the state of Lower Austria, data.salzburg.gv.at; all CC BY 4.0. Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `b79c10a8c3f8d6eb3bb3ac7a927b155d4c6ae3c3b6a6a070652dce0e8bb35972` |
| Sheet `at.bin`, measured | `ccdc14900097f31a464c016beca8584bd8de76250c7abcb1e3b273fba5c41a54` |
| clean queries | `3ffba1e5001f19479f4c317a780ce9d02b79d53978797e32b0851982f5e4b78e` |
| clean truth | `a2519c7ff2ddc7635d67ddbab6611ffffefd2312976ebb6ac8d3293284af3174` |
| clean gridpin raw | `38e62aee219ddcd91f5552cbee33fc08ddbdd003f57549f62e85d81a1547d064` |
| clean nominatim raw | `4716e45501d2caf669a18465bca7e7a81c2f8975ab921b4f538f4d5e621ae7dd` |
| clean photon raw | `6e814edee19e30497fbc9c7558ead24fca3806e6c6779951129ccb0f07e5fdac` |
| distorted queries | `1efcb23d14942dde98d357c281c5244462aafee40312b67af17e4e4434494c97` |
| distorted truth | `feb6e7c380c227b562ae5c721e429a567fe08392f92e98bb009a2941981ea0f0` |
| distorted gridpin raw | `64eaca6d2d0cc0997f8dee7341939aee9c7fc4c3171ddbe03a7ab1c19ae4cc9a` |
| distorted nominatim raw | `118e792144cd75b89fdd5fa7e657b14e64ce94f32c60c861f7cd52ff3c244fad` |
| distorted photon raw | `3ace329978ce624abc7889e8fdabae0fcf9393fbee3baf7b9f2d80a6015b64b2` |
| recorded queries | `ddbbac05c1e499746582ec9f30ce0e20702f6f6be5b82fea0c06b5ef4763a25c` |
| recorded truth | `b64d54560453b16a2ff0d74962879e413ccc77e0bb476778174ea5181a06ba37` |
| recorded gridpin raw | `0300bbf17ef003ed8794fda01b984e77dee75fd56c7228f048daa0df5f7790f8` |
| recorded nominatim raw | `f0c2c65957b1bbb0d670c1e057379e429b91cfba4e88f2b7238bd2893111f171` |
| recorded photon raw | `3ce963493eb8dca0bc8ac5c525100c1ea0c3508ab6addb9f59e8476a36f6f7b6` |

</details>

## France, Italy, the Netherlands, Serbia

Covered by the free sheets. No independent comparison with Photon and Nominatim on a set of at least 1,000 rows
has been made for them yet, so none is shown here.

## What these numbers do not say

- None of these sets is a sample of real human search traffic; the results describe these sets only, not
  arbitrary queries.
- A *level* result is not proof of parity — only that this set cannot tell the two engines apart.
- The query sets and raw answers are retained evidence and are not bundled in the public source checkout; the
  fingerprints above identify them exactly.
