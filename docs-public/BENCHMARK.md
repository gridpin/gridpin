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

**What we tested.** Spain was measured on six comparable sets; this file shows two of them: the clean set where
GridPin is closest to the other services, and the mechanically distorted set where GridPin leads. **On the
other Spanish sets Photon leads.**

- **Andalusia schools, 2,000 rows (clean).** Official school registry of the Junta de Andalucía (CC BY 4.0),
  Andalusia only. Rows whose degree and UTM coordinates in the registry disagree by more than 1 m were excluded
  before sampling. The registry does not document how the point was placed. Truth passed the dependence check
  against all three engines (share of answers within 50 m and exact coordinate matches).
- **Distorted Wikidata, 1,590 rows.** Spanish Wikidata items with a coordinate (P625); each query is
  mechanically perturbed, the truth coordinate is kept byte for byte. The parent queries include locality
  descriptions, so this is not a set of canonical addresses and not observed human noise. One parent row outside
  the Spanish country contour (Overture 2026-08-19.0, land and maritime union) is excluded equally for all three
  engines.

**What it shows.** Distorted addresses: GridPin 34.03%, Photon 29.56%, Nominatim 20.82% — GridPin ahead of
both, beyond chance, though by less than in Germany. Andalusia schools: Photon 63.50% leads; GridPin 59.20% and
Nominatim 60.80% are level (not proof of parity).

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| andalusia | gridpin | 2000 | 1802 | 198 | 887 | 1184 | 1490 | 1638 |
| andalusia | nominatim | 2000 | 1666 | 334 | 700 | 1216 | 1568 | 1613 |
| andalusia | photon | 2000 | 1938 | 62 | 726 | 1270 | 1760 | 1894 |
| distorted | gridpin | 1590 | 1051 | 539 | 388 | 542 | 743 | 961 |
| distorted | nominatim | 1590 | 511 | 1079 | 226 | 331 | 443 | 465 |
| distorted | photon | 1590 | 875 | 715 | 347 | 470 | 626 | 692 |

Exact paired two-sided McNemar tests at ≤150 m:

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| andalusia | Nominatim | 377 | 409 | 807 | 407 | 0.268831 | level — not proof of parity |
| andalusia | Photon | 358 | 444 | 826 | 372 | 0.00266489 | Photon ahead |
| distorted | Nominatim | 343 | 132 | 199 | 916 | 1.09429e-22 | GridPin ahead |
| distorted | Photon | 299 | 227 | 243 | 821 | 0.00193531 | GridPin ahead |

Services: GridPin ran `batch -k 1`, one thread, on 2026-09-28 against the release sheet `spain.bin` (v0.3.0).
Andalusia competitors, 2026-09-25: public Nominatim 5.3.0 (`data_updated` 2026-09-25T02:01:59Z before and
after) and public Photon 1.3.0 (import 2026-09-19T23:03:26Z). Distorted competitors, 2026-09-21: public
Nominatim 5.3.0 (`data_updated` 2026-09-21T20:49:05Z before and after) and local Photon 1.2.0 (import
2026-09-12T23:03:36Z, Spain extract). Competitor answers were collected once and are not re-run for later
GridPin builds.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `9df585faa43b6766e29e14ea77b7153b3d7ae57d39665a5498b7eb8052e32f99` |
| Measured sheet = release `spain.bin` v0.3.0 | `c671b9a46089e32580189ee3c5a65e024779691a50ab26e77f5639023994819b` |
| Andalusia queries | `5340fa7758f3e4dfb635aca80d6643b5912bbe63e0e0d9a7750f00366ba3f523` |
| Andalusia truth | `120fcb317d64960e47029ba88f491efb2d6a63e978a9ffc054a017b236198633` |
| Andalusia GridPin / Nominatim / Photon raw | `ac2a65c770d6babf90859b6e11712f4c3ad91719651b494ed2d2bcf1d59270bf` / `a9e46f982f399228d085bb22aed4e12e609e58bc769eb39539df252650711ed0` / `0e67abcfd7ab18f91bc808a93c0f06bff14d2fa4f68e805525a5c810cc63b979` |
| Distorted queries | `48502015916d75cee0136957f4b3ce418e2f2f6c2b0ccd65a9576537c19cb374` |
| Distorted truth | `cfd8e8f4bca7e9e85be3b894dd2387240360390fea318bc8338985d572ad9b08` |
| Distorted GridPin / Nominatim / Photon raw | `bca381b971524c497325fc66e731ce68faccf9e22da305b7f85ad56be606fa74` / `ee2d2a4f1f40ea2da19e2c748eb8fb63ea60b9782b517c75095745d22ae7d4f2` / `bbd1cda52929e9e9002d1ed44a53d5014cad8342144a3a9a1faa33adf3a6f824` |

</details>

## Brazil · 2026-10-06 · 3 sets

**What we tested.** Three retained sets with known coordinates: clean Wikidata and mechanically distorted
Wikidata (2,376 rows each) and the CNES health-facility register as typed (1,000). Two clean rows outside the
country contour are excluded equally for all three engines. These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin 20.79% and Photon 19.82% are level (not proof of parity), both
well ahead of Nominatim 9.64%. Health-facility register: GridPin 36.80% leads both Photon 28.20% and Nominatim
20.70%, beyond chance. Clean addresses: on clean Brazilian addresses Photon leads too (25.5% vs 23.3%).

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2376 | 1550 | 826 | 271 | 554 | 974 | 1252 |
| clean | nominatim | 2376 | 1009 | 1367 | 172 | 412 | 783 | 884 |
| clean | photon | 2376 | 1494 | 882 | 311 | 607 | 1114 | 1271 |
| distorted | gridpin | 2376 | 1370 | 1006 | 230 | 494 | 847 | 1095 |
| distorted | nominatim | 2376 | 514 | 1862 | 100 | 229 | 413 | 461 |
| distorted | photon | 2376 | 1206 | 1170 | 241 | 471 | 879 | 996 |
| cnes | gridpin | 1000 | 752 | 248 | 270 | 368 | 604 | 707 |
| cnes | nominatim | 1000 | 512 | 488 | 122 | 207 | 449 | 504 |
| cnes | photon | 1000 | 802 | 198 | 160 | 282 | 643 | 756 |

Exact paired two-sided McNemar tests at ≤150 m:

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| distorted | Nominatim | 374 | 109 | 120 | 1,773 | 5.03758e-35 | GridPin ahead |
| distorted | Photon | 278 | 255 | 216 | 1,627 | 0.340635 | level — not proof of parity |
| cnes | Nominatim | 246 | 85 | 122 | 547 | 2.71682e-19 | GridPin ahead |
| cnes | Photon | 202 | 116 | 166 | 516 | 1.63145e-06 | GridPin ahead |

Services: public Nominatim and public Photon, answers collected 2026-09-30 and retained; no new competitor
requests were made for the GridPin build measured on 2026-10-06. Top-1 great-circle distance to independent
truth, computed with `wikidata4_regress.py`.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `84bd75bc3264e71df57d3a76c9d69575ccaa24bcc4cd56975eb353830740cf4f` |
| Measured sheet `br.bin` | `2d415c3a2abfd2df749b6a1d58625c12f8df1328a56248c9bc5eb5628cbc3ac7` |
| Release sheet `brazil.bin` (v0.4.0; metadata-only repack of the measured sheet, 2026-10-10) | `016e102debb05aafad0ae409c3a2acec478b60bb48b74d03210b80dc52d42a6d` |
| clean queries | `9809af6379a64e512768fbabb803fa877e8bf5ecb1ee8d917bba87ac849c7620` |
| clean truth | `1e56d8f5ad0b373846fdda874a9c3ddce42d11f38b4b0d9486b32fe8cfd7b79d` |
| clean gridpin raw | `15514dfa7e48dd18aafeaf8ab7b02626ab71090894c7c57873c247f70e8a36e2` |
| clean nominatim raw | `e9162abee36a515130cf23f1d68d1550189ab959de110b271a9bd5c75465293b` |
| clean photon raw | `031724c133299070a2fcec610474525d94b3fea4c1d55c50f69795db092a0f0f` |
| distorted queries | `3c18a1bb0af824b376a9e49f3ef5d61da9da6c82dcc6d46ad4866270a0d63d83` |
| distorted truth | `81d84bc238830b9f3fabdcd8bf71f2c9d9d7e11c970a3ed079c362902b8d357e` |
| distorted gridpin raw | `fe1e572f68c529575c6770cfa373fb0ca2183b43fb722871e6eeb422f24ce93c` |
| distorted nominatim raw | `7a6634335d3a14412d3ea8b3f5d5b4315546f7953578414f3c6edbc0c41d1acd` |
| distorted photon raw | `04c86c42aaacc64149742891e4355303240b173084f0ceaf0564ec3476e3d390` |
| cnes queries | `4517fba882a2c95df9d6d6afaae83c45dffcc3215b7e9773403cbda32bf9ab00` |
| cnes truth | `79d087f40a5f9a6279006112db497ea4faa5d9efedb85be388b11b6113ce4e93` |
| cnes gridpin raw | `0536f5f3b11d40c1e88b8b0eadcb44c3240223f054c0f448e0cc295ae1cf6d28` |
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
| distorted | gridpin | 3655 | 3374 | 281 | 815 | 1377 | 1997 | 2181 |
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
| Measured GridPin binary | `f2dea2f0b9dc124b9342cb7c404b932c607af92bd77059ce9addb582d9bc5926` |
| Measured sheet `us.bin` | `8fbdf76105057eab264dd40d37e080eeb506c09f23562718b9173035cae1a258` |
| Release sheet `usa.bin` (v0.5.0; metadata-only repack of the measured sheet, 2026-10-23) | `4f3422f4d95939aefbcf454ceebc9a8dd16f78f2a13c5e6660028ddfad712cc0` |
| clean queries | `f5e07a251a447508482fa1b9ead94c4c662d0f6c8f91a28e9eab5b1cf054549e` |
| clean truth | `a7ba4d3492c63372af5af98f6c791e1fa0eb83e61845f528596a944d7bae3dd9` |
| clean gridpin raw | `171f3aa9cc0b6add10521b5d79296216a640c5e0875c9fe29b49342c3944d91f` |
| clean nominatim raw | `b88906d62ac4ba2104ad335e540a1d1d328edcdb9e0eeb924d8bfd4164d9b719` |
| clean photon raw | `e2d2c6cfdd065177895c7a9829c1e147f6b34115d06cfc869dcf26551dfda642` |
| distorted queries | `4159ca5da2e1945327268e89d5a7a7470c07b1e31811478887ce57ab4e14fc01` |
| distorted truth | `5a3e433784eb574b016e72704d4add23013f322cde24e78b5ea5b7e3acc26932` |
| distorted gridpin raw | `a7371389048d8165129e67f311ae0e602e770dccf775f3361dafbda10ea82b26` |
| distorted nominatim raw | `1aa04709b79dea7863559cdece240927926f8d8ea38fb9e6dc3078431bab557e` |
| distorted photon raw | `e5d9d74c3c0f869cf22688c77945259c0725add1d3f4bb2ee6c318192b224c2f` |
| nrhp queries | `661e364034b7efa66323d7f050840c14ec3013b628ae4b4d924a9e6fff901ce1` |
| nrhp truth | `d8db31e9c8b7286005589436f41177fca5c3fcfc2da829582cd1cddd88b5ec50` |
| nrhp gridpin raw | `cca0515929ea29c3ac7005e09e9210e6c8de07585e9c7cd49e5b6ef8b4a39b9c` |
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
25.20%. Clean addresses: on clean Canadian addresses Photon leads (59.1% vs 57.6%; Nominatim 57.2%); the set cannot tell the three apart beyond chance. One
nationwide sheet with point addresses in all provinces and territories; answers carry the Canadian postal code.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2785 | 2703 | 82 | 1062 | 1605 | 1953 | 2049 |
| clean | nominatim | 2785 | 2587 | 198 | 1011 | 1593 | 1912 | 2035 |
| clean | photon | 2785 | 2751 | 34 | 1038 | 1646 | 1988 | 2110 |
| distorted | gridpin | 2785 | 2664 | 121 | 1035 | 1562 | 1901 | 2002 |
| distorted | nominatim | 2785 | 1493 | 1292 | 602 | 910 | 1109 | 1185 |
| distorted | photon | 2785 | 2453 | 332 | 827 | 1259 | 1535 | 1652 |
| tafl | gridpin | 1000 | 810 | 190 | 186 | 395 | 625 | 701 |
| tafl | nominatim | 1000 | 605 | 395 | 131 | 252 | 425 | 537 |
| tafl | photon | 1000 | 806 | 194 | 204 | 393 | 607 | 696 |

Exact paired two-sided McNemar tests at ≤150 m:

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 395 | 383 | 1,210 | 797 | 0.693335 | level |
| clean | Photon | 350 | 391 | 1,255 | 789 | 0.141662 | level |
| distorted | Nominatim | 870 | 218 | 692 | 1,005 | 1.18103e-92 | GridPin ahead |
| distorted | Photon | 627 | 324 | 935 | 899 | 5.20771e-23 | GridPin ahead |
| tafl | Nominatim | 202 | 59 | 193 | 546 | 1.70685e-19 | GridPin ahead |
| tafl | Photon | 122 | 120 | 273 | 485 | 0.948763 | level |

Services: public Nominatim and public Photon, answers collected 2026-10-28 and retained; no new competitor
requests were made for the GridPin build measured on 2026-10-30. Top-1 great-circle distance to independent
truth, computed with `wikidata4_regress.py`.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `f2dea2f0b9dc124b9342cb7c404b932c607af92bd77059ce9addb582d9bc5926` |
| Measured sheet `ca.bin` | `fcd4d9a9d1c5a1540722a66e7cad470ec515525f333df5f9ddfddea337449b44` |
| Release sheet `canada.bin` (v0.6.0; metadata-only repack of the measured sheet, 2026-10-30) | `234515843c54b6c4feb93ab83c7b023a3e14beec8357c6d570eeed0f66f35400` |
| clean queries | `401609e84a568e00bd430f2491431d414635988c54b6191df5242d54b7a8be40` |
| clean truth | `3ff8483c360b597a95b2da76cc29d22311f99bc6b6c2e550b8ee06f92c1e0153` |
| clean gridpin raw | `c6a47b61d14db89d285dde66ac5c901edf8a1f3fcd54af127a950bf255594683` |
| clean nominatim raw | `222b8a48d3e87f406e0e9b1764e6c79339c7da358d673fba6a111561f8c39477` |
| clean photon raw | `8609334d60f7cc673d83dde7898f59bccdd46551dea57609439cf9306ffa5568` |
| distorted queries | `e705a0f57d7423c49c7f66fd4fa06ea5083c744fedae226be46c7ece60557434` |
| distorted truth | `c06654e2f12da2f88fd1ea6e0e3e3f9c5a485c9f5e6922ff8a0469c0d01e41bb` |
| distorted gridpin raw | `da526f9c0245a21691d79c3618148621ac60574c237f04783ff2cfcd036b9e0f` |
| distorted nominatim raw | `ea8dc780de77735515532febb8cfd0cc4c110a085341d844e9958fd914766afb` |
| distorted photon raw | `eb8517e1452087ea4b622d4b6a558fc4edfb0732731a912f27202ba88af54015` |
| tafl queries | `f913520c7f93508606b9974a7a9fb6bd40209264ff4a570f111aa8a5c5127262` |
| tafl truth | `b0e00a314851314ef31720e380025a1dff06e6df9bd4c6aaa1dcbb188d78b605` |
| tafl gridpin raw | `74c865d84f0cf67127983b69d90b7de59b84ddfbcd55fb7ee7ad9e460805646c` |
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
| Measured GridPin binary | `31b2fb15857fc52f44aaa0709e6045d4083d2c5b9a1d52fa8ee4785eea192c53` |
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
| distorted | gridpin | 2000 | 1914 | 86 | 1169 | 1590 | 1727 | 1798 |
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
| Measured GridPin binary | `31b2fb15857fc52f44aaa0709e6045d4083d2c5b9a1d52fa8ee4785eea192c53` |
| Sheet `cz.bin`, measured | `1c9cb0028a682ee8ea321a02ea71702d3ac4f25d5652b24dec90a367f5b5ae1c` |
| clean queries | `d106cdcd682ebb62bada104a3e8c753d1fec29e44c5b6624bf69dd211059a2b0` |
| clean truth | `417816125b126193cb1a99021a2e541e4f38d0aa9f480a160bd7f51fc8496c30` |
| clean gridpin raw | `81e61718ff2c4f4d1f1776681a3e489d246f894c0ea2c2f4f68c6cd3866b01d1` |
| clean nominatim raw | `163121145922c6d665ab3d9bf4b0d6862c6ac83a9c8fbd30a23492775ace038a` |
| clean photon raw | `14a45a114eeac6d9d09831e32cc9aa3d648dd59ab4deb92dc35a50526fa3a4bc` |
| distorted queries | `6a930b6cf87a6e55813721afadd9fe08cf1eaccadd8f91290a37360716b6afed` |
| distorted truth | `ad1cb78f8ad0d942daa7e645882638f380117870f88626ba832adbbd450d0fab` |
| distorted gridpin raw | `30f55d8134503f94322aa1b7e25b1f9929ac8a899d17992de33b9f299279d53e` |
| distorted nominatim raw | `b0a72ba63682fff26f9cfdb9e8875be4d6425bad4f821c670f93bfa62bd061ef` |
| distorted photon raw | `39ab484e8149700bed2553976ed64ec65b8387017e1c19e7717c81205957cc4e` |
| recorded queries | `0b003ad66cc3902292c531de9e41ba92f46de0b9fb0c1d8d31b61318df1feb99` |
| recorded truth | `a444f6c50ca0c81b86fd8373bfdb12a4a99443d5750b8390c077d543a5265edb` |
| recorded gridpin raw | `118038c16e336c209884547c21c0dd87e942835f64d3e22b8bf55270d7bc67c7` |
| recorded nominatim raw | `2f3cf23dd49e7db246d84866c065b84d30d286f3efdd8d6f94e49c28f81d4707` |
| recorded photon raw | `eb9593708fab232e3769e36747ac7b6b45aee011823c8cea7c35584093692a85` |

</details>

## Portugal · 2026-12-14 · 3 sets

**What we tested.** Three sets with known coordinates: 2,000 clean addresses (874 courts, registries and notaries of the Ministry of Justice map, 758 citizen service desks as the state agency ARTE lists them, and 368 places from Wikidata), the same 2,000 with one mechanical distortion each, and 1,000 sites as their operators recorded them: 400 fuel stations of the DGEG list, 400 Mobi.E charging sites and 200 InPost parcel lockers. GridPin answered with the address file and its places layer (the --poi option). These sets are not observed human search traffic.

**What it shows.** Distorted addresses: GridPin leads both (43.6% vs 27.9% and 15.2%), beyond chance. Sites as recorded: GridPin is level with Photon and ahead of Nominatim beyond chance (38.2% vs 36.3% and 25.4%). Clean addresses: GridPin leads both (47.2% vs 32.5% and 21.1%), beyond chance; on justice services 44.6% vs 27.9% and 18.6%, on citizen desks 56.5% vs 34.7% and 18.5%, on Wikidata places 34.5% vs 38.6% and 32.1% (Photon is higher there). The address data are the residential addresses of 2017, so a court or a fuel station often stands at a number the file does not hold, and the answer is the nearest house of the street. The point of a station or a charger is the pump or the parking space, so a right answer can stand beyond 150 m.

| Set | Engine | N | Found | Empty | ≤50 m | ≤150 m | ≤1,000 m | ≤5,000 m |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | gridpin | 2000 | 1770 | 230 | 528 | 945 | 1417 | 1526 |
| clean | nominatim | 2000 | 880 | 1120 | 247 | 421 | 614 | 661 |
| clean | photon | 2000 | 1258 | 742 | 395 | 649 | 978 | 1049 |
| distorted | gridpin | 2000 | 1706 | 294 | 494 | 872 | 1302 | 1410 |
| distorted | nominatim | 2000 | 645 | 1355 | 179 | 304 | 444 | 481 |
| distorted | photon | 2000 | 1215 | 785 | 338 | 559 | 846 | 917 |
| recorded | gridpin | 1000 | 839 | 161 | 211 | 382 | 694 | 792 |
| recorded | nominatim | 1000 | 524 | 476 | 123 | 254 | 460 | 503 |
| recorded | photon | 1000 | 686 | 314 | 172 | 363 | 623 | 666 |

| Set | Comparator | GridPin only | Comparator only | Both | Neither | p | Reading |
|---|---|---:|---:|---:|---:|---:|---|
| clean | Nominatim | 647 | 123 | 298 | 932 | 1.19406e-86 | GridPin ahead |
| clean | Photon | 496 | 200 | 449 | 855 | 6.62641e-30 | GridPin ahead |
| distorted | Nominatim | 663 | 95 | 209 | 1,033 | 1.17487e-105 | GridPin ahead |
| distorted | Photon | 508 | 195 | 364 | 933 | 4.85152e-33 | GridPin ahead |
| recorded | Nominatim | 217 | 89 | 165 | 529 | 1.71505e-13 | GridPin ahead |
| recorded | Photon | 165 | 146 | 217 | 472 | 0.307398 | no clear difference |

Services: public Nominatim and public Photon; answers collected 2026-12-09 and retained. Top-1 great-circle distance to
independent truth, computed with `wikidata4_regress.py`. Courts and registries: Ministry of Justice (DGPJ), map of justice services. Citizen desks: ARTE. Fuel stations: DGEG. Chargers: Mobi.E. Lockers: InPost. Only counts are published; the sets themselves are not.

<details><summary>Data fingerprints (SHA-256)</summary>

| Artifact | SHA-256 |
|---|---|
| Measured GridPin binary | `31b2fb15857fc52f44aaa0709e6045d4083d2c5b9a1d52fa8ee4785eea192c53` |
| Sheet `pt.bin`, measured | `7ee5d8e52c8fc70e66dc166fcfea503769e1abe3d31906f59e1cf568bffb4412` |
| Places layer `pt_poi.bin`, measured | `74ad68974256a0cf45bed66524f88ed7199bdafb42e0d7204808ed7cde7a85f4` |
| clean queries | `ac6d955d5b355f84d9f941953bf59799f194a3661ca59e05872c87a705e5722f` |
| clean truth | `cb569554377bdd0bd5a07af9e38dacaa93e148e46830fef2b0e79fcdf545c54b` |
| clean gridpin raw | `44e305d35a3b8644002c7d7796891494e13e2a6727c430084568b3f31d6481da` |
| clean nominatim raw | `3ea1d8c9a2a1bcddfa6842615010a3c1cf0c9d603b95004a7ee4652a8f3a5960` |
| clean photon raw | `e2b89efd0074b69fd03ffda9e1ea83e686045f73af4a20d28a451ee53d90604b` |
| distorted queries | `6592edf08c470e77c9d2c6149514e71427b34214dc323f221587ab377c8459b0` |
| distorted truth | `9504bc697198a773eca09668933ec8b272e7a13f33014f51efc43e45d3f2627f` |
| distorted gridpin raw | `01103aef68cd27b7cf97b7fe6cfd2b569f45c1609a42eafdaa528b00ae93a0be` |
| distorted nominatim raw | `c8f433778d98218cc4287eb6a2854499d88ab20eacf3727b6b5aef1ca0fff5a4` |
| distorted photon raw | `dcbb457fad1d377acc43bc37b28e672bcdf6567a6663891b28e9852422337b90` |
| recorded queries | `52d3ee4962093b0ae4075b98ea3ab28d4648ffd4f1bc0dc1bd273916ab433a0c` |
| recorded truth | `6bc2f6f47aea87f85833be2c350dc86bd67f21b18d2b90046d27e58c552db3f5` |
| recorded gridpin raw | `196c8c1074023c8997dbdb3701a0d1cd9c422b6ca72a75c96fe91b8d0acde064` |
| recorded nominatim raw | `06656e8edaa5894700f87eacb16c15ac493c201857ae9a45a94b729441d03257` |
| recorded photon raw | `d231491d74b05f4d85291cf05615d32438245d3ac7d55c1a4dbb6b3b9f8ebe1d` |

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
