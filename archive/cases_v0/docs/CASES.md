# Case Pictures

Every case in `input/`, drawn by `scripts/draw_cases.py` (run it again after changing a case). The format of the files is in [SCHEMA.md](SCHEMA.md).

## How to read a picture

- **Opening hours** (top). One row per POI, one column per day. A bar runs from the window's `open` to its `close`: the visit must start and end inside it. No bar means the POI is closed that day. Every case with one window shared by all POIs (family A, bridge, hard) is drawn on the same 08:00–19:00 scale, so their close times compare directly, and the panel title gives that window exactly. Family B and the impossible cases are drawn on the hours their windows need. There is a gridline every hour.
- **Map** (bottom). The hotel (square) and the POIs (dots), placed so that distance on the page matches travel time as closely as a flat map allows. The travel times are not exact distances in a plane, so the map is approximate: across all cases, half of all pairs are within 0.3 min of their travel time and 90% within 1.8 min. The last column of the table below gives each case's median error. Use the travel matrix for exact times.
- **Arrows** are the ordering rules, pointing from the POI that must be visited first.
- **Scale bar** (bottom left of the map) is `max_leg_travel`: no single leg may be longer. Cases without a leg limit show 10 min instead.
- **Colour** is the visit length: blue for 60 min, orange for 30 min, the same in both panels.
- The subtitle gives the days, POIs and constraints. `min_rest` is not drawn: it is one block of at least that many minutes between two visits, on every day with 2 or more visits.

## All cases

Open days is the average number of days a POI is open. Visit min is the total of all visit lengths. Map error is the median gap, in minutes, between map distance and travel time.

| Case | Group | Id | Level | Days | POIs | Open days | Visit min | Rules | Max leg | Rest | Window | Map error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [case_001](#case_001) | Family A | `d5_n40_01` | a | 5 | 40 | 2.6 | 1770 | 0 | off | off | 09:00–17:24 | 0.2 |
| [case_002](#case_002) | Family A | `d5_n40_01_b` | b | 5 | 40 | 2.6 | 1770 | 2 | off | off | 09:00–17:24 | 0.2 |
| [case_003](#case_003) | Family A | `d5_n40_01_c` | c | 5 | 40 | 2.6 | 1770 | 1 | 27 | off | 09:00–17:24 | 0.2 |
| [case_004](#case_004) | Family A | `d5_n40_01_d` | d | 5 | 40 | 2.6 | 1770 | 1 | 27 | 10 | 09:00–17:24 | 0.2 |
| [case_005](#case_005) | Family A | `d5_n40_02` | a | 5 | 40 | 2.2 | 1800 | 0 | off | off | 09:00–17:14 | 0.2 |
| [case_006](#case_006) | Family A | `d5_n40_02_b` | b | 5 | 40 | 2.2 | 1800 | 1 | off | off | 09:00–17:14 | 0.2 |
| [case_007](#case_007) | Family A | `d5_n40_02_c` | c | 5 | 40 | 2.2 | 1800 | 1 | 25 | off | 09:00–17:14 | 0.2 |
| [case_008](#case_008) | Family A | `d5_n40_02_d` | d | 5 | 40 | 2.2 | 1800 | 1 | 25 | 5 | 09:00–17:14 | 0.2 |
| [case_009](#case_009) | Family A | `d5_n40_03` | a | 5 | 40 | 2.2 | 1770 | 0 | off | off | 09:00–17:00 | 0.2 |
| [case_010](#case_010) | Family A | `d5_n40_03_b` | b | 5 | 40 | 2.2 | 1770 | 2 | off | off | 09:00–17:00 | 0.2 |
| [case_011](#case_011) | Family A | `d5_n40_03_c` | c | 5 | 40 | 2.2 | 1770 | 1 | 28 | off | 09:00–17:00 | 0.2 |
| [case_012](#case_012) | Family A | `d5_n40_04` | a | 5 | 40 | 2.2 | 1740 | 0 | off | off | 09:00–17:08 | 0.2 |
| [case_013](#case_013) | Family A | `d5_n40_04_b` | b | 5 | 40 | 2.2 | 1740 | 2 | off | off | 09:00–17:08 | 0.2 |
| [case_014](#case_014) | Family A | `d5_n40_04_c` | c | 5 | 40 | 2.2 | 1740 | 1 | 27 | off | 09:00–17:08 | 0.2 |
| [case_015](#case_015) | Family A | `d5_n40_04_d` | d | 5 | 40 | 2.2 | 1740 | 1 | 18 | 46 | 09:00–17:08 | 0.2 |
| [case_016](#case_016) | Family B | `T4_d5_n40_b02_dur60_b` | b | 5 | 40 | 4.7 | 2400 | 1 | off | off | 40 windows | 1.6 |
| [case_017](#case_017) | Family B | `T4_d5_n40_b03_dur30_a` | a | 5 | 40 | 4.7 | 1200 | 0 | off | off | 39 windows | 1.6 |
| [case_018](#case_018) | Family B | `T4_d5_n40_b03_dur30_b` | b | 5 | 40 | 4.7 | 1200 | 2 | off | off | 39 windows | 1.6 |
| [case_019](#case_019) | Family B | `T4_d5_n40_b03_dur30_d` | d | 5 | 40 | 4.7 | 1200 | 2 | 26 | 35 | 39 windows | 1.6 |
| [case_020](#case_020) | Family B | `T4_d5_n40_b03_dur60_d` | d | 5 | 40 | 4.7 | 2400 | 3 | 30 | 39 | 38 windows | 1.6 |
| [case_021](#case_021) | Family B | `T4_d5_n40_b04_dur30_a` | a | 5 | 40 | 4.7 | 1200 | 0 | off | off | 40 windows | 1.6 |
| [case_022](#case_022) | Family B | `T4_d5_n40_b04_dur30_b` | b | 5 | 40 | 4.7 | 1200 | 1 | off | off | 40 windows | 1.6 |
| [case_023](#case_023) | Family B | `T4_d5_n40_b04_dur30_c` | c | 5 | 40 | 4.7 | 1200 | 1 | 25 | off | 40 windows | 1.6 |
| [case_024](#case_024) | Family B | `T4_d5_n40_b04_dur30_d` | d | 5 | 40 | 4.7 | 1200 | 1 | 25 | 190 | 40 windows | 1.6 |
| [case_025](#case_025) | Family B | `T4_d5_n40_b04_dur60_a` | a | 5 | 40 | 4.7 | 2400 | 0 | off | off | 40 windows | 1.6 |
| [case_026](#case_026) | Family B | `T4_d5_n40_b04_dur60_b` | b | 5 | 40 | 4.7 | 2400 | 2 | off | off | 40 windows | 1.6 |
| [case_027](#case_027) | Family B | `T4_d5_n40_b04_dur60_c` | c | 5 | 40 | 4.7 | 2400 | 2 | 29 | off | 40 windows | 1.6 |
| [case_028](#case_028) | Family B | `T4_d5_n40_b04_dur60_d` | d | 5 | 40 | 4.7 | 2400 | 2 | 29 | 81 | 40 windows | 1.6 |
| [case_029](#case_029) | Family A | `d5_n40_05` | a | 5 | 40 | 2.1 | 1860 | 0 | off | off | 09:00–17:29 | 0.2 |
| [case_030](#case_030) | Family A | `d5_n40_05_b` | b | 5 | 40 | 2.1 | 1860 | 1 | off | off | 09:00–17:29 | 0.2 |
| [case_031](#case_031) | Family A | `d5_n40_05_c` | c | 5 | 40 | 2.1 | 1860 | 1 | 40 | off | 09:00–17:29 | 0.2 |
| [case_032](#case_032) | Family A | `d5_n40_05_d` | d | 5 | 40 | 2.1 | 1860 | 1 | 28 | 10 | 09:00–17:29 | 0.2 |
| [case_033](#case_033) | Family A | `d5_n40_06` | a | 5 | 40 | 2.5 | 1620 | 0 | off | off | 09:00–17:07 | 0.2 |
| [case_034](#case_034) | Family A | `d5_n40_06_b` | b | 5 | 40 | 2.5 | 1620 | 1 | off | off | 09:00–17:07 | 0.2 |
| [case_035](#case_035) | Family A | `d5_n40_06_c` | c | 5 | 40 | 2.5 | 1620 | 1 | 42 | off | 09:00–17:07 | 0.2 |
| [case_036](#case_036) | Family A | `d5_n40_06_d` | d | 5 | 40 | 2.5 | 1620 | 1 | 22 | 5 | 09:00–17:07 | 0.2 |
| [case_037](#case_037) | Family A | `d5_n40_07` | a | 5 | 40 | 2.5 | 1890 | 0 | off | off | 09:00–18:07 | 0.2 |
| [case_038](#case_038) | Family A | `d5_n40_07_b` | b | 5 | 40 | 2.5 | 1890 | 2 | off | off | 09:00–18:07 | 0.2 |
| [case_039](#case_039) | Family A | `d5_n40_07_c` | c | 5 | 40 | 2.5 | 1890 | 1 | 29 | off | 09:00–18:07 | 0.2 |
| [case_040](#case_040) | Bridge | `d5_n40_hb07_d_s50` | d | 5 | 40 | 2.0 | 1740 | 1 | 30 | 5 | 09:00–17:25 | 0.2 |
| [case_041](#case_041) | Bridge | `d5_n40_hb02_d_s40` | d | 5 | 40 | 2.4 | 1800 | 1 | 23 | 18 | 09:00–17:42 | 0.2 |
| [case_042](#case_042) | Bridge | `d5_n40_hb16_d_s31` | d | 5 | 40 | 2.1 | 1710 | 1 | 22 | 22 | 09:00–17:00 | 0.2 |
| [case_043](#case_043) | Bridge | `d5_n40_hb21_d_s25` | d | 5 | 40 | 2.1 | 1740 | 1 | 23 | 37 | 09:00–17:13 | 0.2 |
| [case_044](#case_044) | Bridge | `d5_n40_hb20_d_s19` | d | 5 | 40 | 2.2 | 1860 | 2 | 22 | 28 | 09:00–17:36 | 0.2 |
| [case_045](#case_045) | Bridge | `d5_n40_hb01_d_s15` | d | 5 | 40 | 2.2 | 1770 | 2 | 20 | 31 | 09:00–17:03 | 0.2 |
| [case_046](#case_046) | Bridge | `d5_n40_hb15_d_s12` | d | 5 | 40 | 2.4 | 1920 | 2 | 18 | 35 | 09:00–17:28 | 0.2 |
| [case_047](#case_047) | Bridge | `d5_n40_hb10_d_s10` | d | 5 | 40 | 2.3 | 1830 | 3 | 20 | 35 | 09:00–17:08 | 0.2 |
| [case_048](#case_048) | Bridge | `d5_n40_hb06_d_s8` | d | 5 | 40 | 2.5 | 1770 | 3 | 18 | 39 | 09:00–16:42 | 0.2 |
| [case_049](#case_049) | Bridge | `d5_n40_hb12_d_s6` | d | 5 | 40 | 2.4 | 1650 | 3 | 19 | 32 | 09:00–16:17 | 0.2 |
| [case_050](#case_050) | Hard | `d5_n40_hb01_d` | d | 5 | 40 | 2.2 | 1770 | 3 | 18 | 46 | 09:00–16:48 | 0.2 |
| [case_051](#case_051) | Hard | `d5_n40_hb02_d` | d | 5 | 40 | 2.4 | 1800 | 3 | 17 | 58 | 09:00–17:02 | 0.2 |
| [case_052](#case_052) | Hard | `d5_n40_hb03_d` | d | 5 | 40 | 2.1 | 1740 | 3 | 18 | 60 | 09:00–16:46 | 0.2 |
| [case_053](#case_053) | Hard | `d5_n40_hb04_d` | d | 5 | 40 | 2.3 | 1800 | 3 | 20 | 64 | 09:00–17:04 | 0.2 |
| [case_054](#case_054) | Hard | `d5_n40_hb06_d` | d | 5 | 40 | 2.5 | 1770 | 3 | 17 | 47 | 09:00–16:34 | 0.2 |
| [case_055](#case_055) | Hard | `d5_n40_hb07_d` | d | 5 | 40 | 2.0 | 1740 | 3 | 22 | 49 | 09:00–16:35 | 0.2 |
| [case_056](#case_056) | Hard | `d5_n40_hb08_d` | d | 5 | 40 | 2.3 | 1770 | 3 | 20 | 58 | 09:00–16:46 | 0.2 |
| [case_057](#case_057) | Hard | `d5_n40_hb10_d` | d | 5 | 40 | 2.3 | 1830 | 3 | 19 | 45 | 09:00–16:58 | 0.2 |
| [case_058](#case_058) | Hard | `d5_n40_hb11_d` | d | 5 | 40 | 2.2 | 1770 | 3 | 16 | 67 | 09:00–16:52 | 0.2 |
| [case_059](#case_059) | Hard | `d5_n40_hb12_d` | d | 5 | 40 | 2.4 | 1650 | 3 | 18 | 38 | 09:00–16:11 | 0.2 |
| [case_060](#case_060) | Hard | `d5_n40_hb13_d` | d | 5 | 40 | 2.5 | 1860 | 3 | 22 | 54 | 09:00–17:12 | 0.2 |
| [case_061](#case_061) | Hard | `d5_n40_hb14_d` | d | 5 | 40 | 2.3 | 1920 | 3 | 22 | 39 | 09:00–17:11 | 0.2 |
| [case_062](#case_062) | Hard | `d5_n40_hb15_d` | d | 5 | 40 | 2.4 | 1920 | 3 | 16 | 47 | 09:00–17:16 | 0.2 |
| [case_063](#case_063) | Hard | `d5_n40_hb16_d` | d | 5 | 40 | 2.1 | 1710 | 3 | 17 | 53 | 09:00–16:29 | 0.2 |
| [case_064](#case_064) | Hard | `d5_n40_hb17_d` | d | 5 | 40 | 2.1 | 1800 | 3 | 20 | 41 | 09:00–16:46 | 0.2 |
| [case_065](#case_065) | Hard | `d5_n40_hb18_d` | d | 5 | 40 | 2.3 | 1800 | 3 | 19 | 67 | 09:00–16:59 | 0.2 |
| [case_066](#case_066) | Hard | `d5_n40_hb19_d` | d | 5 | 40 | 2.4 | 1650 | 3 | 19 | 74 | 09:00–16:38 | 0.2 |
| [case_067](#case_067) | Hard | `d5_n40_hb20_d` | d | 5 | 40 | 2.2 | 1860 | 3 | 19 | 47 | 09:00–17:17 | 0.2 |
| [case_068](#case_068) | Hard | `d5_n40_hb21_d` | d | 5 | 40 | 2.1 | 1740 | 3 | 19 | 62 | 09:00–16:48 | 0.2 |
| [case_069](#case_069) | Hard | `d5_n40_hb22_d` | d | 5 | 40 | 2.5 | 1830 | 3 | 21 | 53 | 09:00–17:09 | 0.2 |
| [impossible_001](#impossible_001) | Impossible | `impossible_001` | a | 1 | 10 | 0.9 | 600 | 0 | off | off | 9 windows | 1.5 |
| [impossible_002](#impossible_002) | Impossible | `impossible_002` | a | 2 | 15 | 1.6 | 900 | 0 | off | off | 14 windows | 1.6 |
| [impossible_003](#impossible_003) | Impossible | `impossible_003` | c | 3 | 24 | 2.7 | 720 | 1 | 26 | off | 24 windows | 1.5 |
| [impossible_004](#impossible_004) | Impossible | `impossible_004` | d | 1 | 15 | 1.0 | 450 | 2 | 29 | 147 | 15 windows | 1.6 |
| [impossible_005](#impossible_005) | Impossible | `impossible_005` | a | 1 | 10 | 1.0 | 300 | 0 | off | off | 9 windows | 1.4 |
| [impossible_006](#impossible_006) | Impossible | `impossible_006` | a | 2 | 15 | 1.7 | 900 | 0 | off | off | 14 windows | 1.6 |
| [impossible_007](#impossible_007) | Impossible | `impossible_007` | a | 3 | 24 | 2.6 | 720 | 0 | off | off | 23 windows | 1.6 |
| [impossible_008](#impossible_008) | Impossible | `impossible_008` | d | 3 | 24 | 2.8 | 1440 | 3 | 26 | 104 | 23 windows | 1.6 |
| [impossible_009](#impossible_009) | Impossible | `impossible_009` | b | 1 | 10 | 1.0 | 600 | 3 | off | off | 10 windows | 1.5 |
| [impossible_010](#impossible_010) | Impossible | `impossible_010` | b | 2 | 15 | 1.6 | 450 | 2 | off | off | 14 windows | 1.6 |
| [impossible_011](#impossible_011) | Impossible | `impossible_011` | c | 3 | 24 | 2.5 | 720 | 5 | 27 | off | 23 windows | 1.6 |
| [impossible_012](#impossible_012) | Impossible | `impossible_012` | d | 2 | 15 | 1.7 | 900 | 5 | 20 | 89 | 15 windows | 1.6 |
| [impossible_013](#impossible_013) | Impossible | `impossible_013` | a | 1 | 15 | 1.0 | 450 | 0 | off | off | 00:00–24:00 | 12.7 |
| [impossible_014](#impossible_014) | Impossible | `impossible_014` | b | 1 | 15 | 1.0 | 900 | 3 | off | off | 00:00–24:00 | 6.1 |
| [impossible_015](#impossible_015) | Impossible | `impossible_015` | a | 2 | 15 | 1.5 | 900 | 0 | off | off | 10 windows | 1.6 |
| [impossible_016](#impossible_016) | Impossible | `impossible_016` | b | 3 | 24 | 3.0 | 720 | 1 | off | off | 00:00–24:00 | 30.5 |

## Family A

case_001–case_015 and case_029–case_039. One window shared by every POI, each POI open on about 2 to 3 of the 5 days, levels a to d.

### case_001

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 09:00–17:24 · rules: none

![case_001: map of POIs and opening hours per day](cases/case_001.svg)

### case_002

5 days · 40 POIs · 2 ordering rules · max leg off · min rest off · window 09:00–17:24 · rules: `P16 → P7`, `P31 → P16`

![case_002: map of POIs and opening hours per day](cases/case_002.svg)

### case_003

5 days · 40 POIs · 1 ordering rule · max leg 27 min · min rest off · window 09:00–17:24 · rules: `P16 → P32`

![case_003: map of POIs and opening hours per day](cases/case_003.svg)

### case_004

5 days · 40 POIs · 1 ordering rule · max leg 27 min · min rest 10 min · window 09:00–17:24 · rules: `P16 → P32`

![case_004: map of POIs and opening hours per day](cases/case_004.svg)

### case_005

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 09:00–17:14 · rules: none

![case_005: map of POIs and opening hours per day](cases/case_005.svg)

### case_006

5 days · 40 POIs · 1 ordering rule · max leg off · min rest off · window 09:00–17:14 · rules: `P4 → P17`

![case_006: map of POIs and opening hours per day](cases/case_006.svg)

### case_007

5 days · 40 POIs · 1 ordering rule · max leg 25 min · min rest off · window 09:00–17:14 · rules: `P4 → P17`

![case_007: map of POIs and opening hours per day](cases/case_007.svg)

### case_008

5 days · 40 POIs · 1 ordering rule · max leg 25 min · min rest 5 min · window 09:00–17:14 · rules: `P4 → P17`

![case_008: map of POIs and opening hours per day](cases/case_008.svg)

### case_009

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 09:00–17:00 · rules: none

![case_009: map of POIs and opening hours per day](cases/case_009.svg)

### case_010

5 days · 40 POIs · 2 ordering rules · max leg off · min rest off · window 09:00–17:00 · rules: `P24 → P35`, `P14 → P27`

![case_010: map of POIs and opening hours per day](cases/case_010.svg)

### case_011

5 days · 40 POIs · 1 ordering rule · max leg 28 min · min rest off · window 09:00–17:00 · rules: `P34 → P19`

![case_011: map of POIs and opening hours per day](cases/case_011.svg)

### case_012

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 09:00–17:08 · rules: none

![case_012: map of POIs and opening hours per day](cases/case_012.svg)

### case_013

5 days · 40 POIs · 2 ordering rules · max leg off · min rest off · window 09:00–17:08 · rules: `P15 → P37`, `P18 → P27`

![case_013: map of POIs and opening hours per day](cases/case_013.svg)

### case_014

5 days · 40 POIs · 1 ordering rule · max leg 27 min · min rest off · window 09:00–17:08 · rules: `P40 → P26`

![case_014: map of POIs and opening hours per day](cases/case_014.svg)

### case_015

5 days · 40 POIs · 1 ordering rule · max leg 18 min · min rest 46 min · window 09:00–17:08 · rules: `P13 → P9`

![case_015: map of POIs and opening hours per day](cases/case_015.svg)

### case_029

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 09:00–17:29 · rules: none

![case_029: map of POIs and opening hours per day](cases/case_029.svg)

### case_030

5 days · 40 POIs · 1 ordering rule · max leg off · min rest off · window 09:00–17:29 · rules: `P24 → P8`

![case_030: map of POIs and opening hours per day](cases/case_030.svg)

### case_031

5 days · 40 POIs · 1 ordering rule · max leg 40 min · min rest off · window 09:00–17:29 · rules: `P24 → P8`

![case_031: map of POIs and opening hours per day](cases/case_031.svg)

### case_032

5 days · 40 POIs · 1 ordering rule · max leg 28 min · min rest 10 min · window 09:00–17:29 · rules: `P24 → P8`

![case_032: map of POIs and opening hours per day](cases/case_032.svg)

### case_033

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 09:00–17:07 · rules: none

![case_033: map of POIs and opening hours per day](cases/case_033.svg)

### case_034

5 days · 40 POIs · 1 ordering rule · max leg off · min rest off · window 09:00–17:07 · rules: `P15 → P34`

![case_034: map of POIs and opening hours per day](cases/case_034.svg)

### case_035

5 days · 40 POIs · 1 ordering rule · max leg 42 min · min rest off · window 09:00–17:07 · rules: `P16 → P2`

![case_035: map of POIs and opening hours per day](cases/case_035.svg)

### case_036

5 days · 40 POIs · 1 ordering rule · max leg 22 min · min rest 5 min · window 09:00–17:07 · rules: `P16 → P2`

![case_036: map of POIs and opening hours per day](cases/case_036.svg)

### case_037

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 09:00–18:07 · rules: none

![case_037: map of POIs and opening hours per day](cases/case_037.svg)

### case_038

5 days · 40 POIs · 2 ordering rules · max leg off · min rest off · window 09:00–18:07 · rules: `P6 → P15`, `P15 → P22`

![case_038: map of POIs and opening hours per day](cases/case_038.svg)

### case_039

5 days · 40 POIs · 1 ordering rule · max leg 29 min · min rest off · window 09:00–18:07 · rules: `P37 → P29`

![case_039: map of POIs and opening hours per day](cases/case_039.svg)

## Family B

case_016–case_028. Each POI has its own window on each day and is open on 4 or 5 days; all visits in a case are the same length.

### case_016

5 days · 40 POIs · 1 ordering rule · max leg off · min rest off · window 40 windows · rules: `P27 → P20`

![case_016: map of POIs and opening hours per day](cases/case_016.svg)

### case_017

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 39 windows · rules: none

![case_017: map of POIs and opening hours per day](cases/case_017.svg)

### case_018

5 days · 40 POIs · 2 ordering rules · max leg off · min rest off · window 39 windows · rules: `P8 → P22`, `P7 → P22`

![case_018: map of POIs and opening hours per day](cases/case_018.svg)

### case_019

5 days · 40 POIs · 2 ordering rules · max leg 26 min · min rest 35 min · window 39 windows · rules: `P8 → P22`, `P7 → P22`

![case_019: map of POIs and opening hours per day](cases/case_019.svg)

### case_020

5 days · 40 POIs · 3 ordering rules · max leg 30 min · min rest 39 min · window 38 windows · rules: `P12 → P27`, `P12 → P15`, `P12 → P22`

![case_020: map of POIs and opening hours per day](cases/case_020.svg)

### case_021

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 40 windows · rules: none

![case_021: map of POIs and opening hours per day](cases/case_021.svg)

### case_022

5 days · 40 POIs · 1 ordering rule · max leg off · min rest off · window 40 windows · rules: `P16 → P20`

![case_022: map of POIs and opening hours per day](cases/case_022.svg)

### case_023

5 days · 40 POIs · 1 ordering rule · max leg 25 min · min rest off · window 40 windows · rules: `P16 → P20`

![case_023: map of POIs and opening hours per day](cases/case_023.svg)

### case_024

5 days · 40 POIs · 1 ordering rule · max leg 25 min · min rest 190 min · window 40 windows · rules: `P16 → P20`

![case_024: map of POIs and opening hours per day](cases/case_024.svg)

### case_025

5 days · 40 POIs · 0 ordering rules · max leg off · min rest off · window 40 windows · rules: none

![case_025: map of POIs and opening hours per day](cases/case_025.svg)

### case_026

5 days · 40 POIs · 2 ordering rules · max leg off · min rest off · window 40 windows · rules: `P17 → P20`, `P33 → P26`

![case_026: map of POIs and opening hours per day](cases/case_026.svg)

### case_027

5 days · 40 POIs · 2 ordering rules · max leg 29 min · min rest off · window 40 windows · rules: `P17 → P20`, `P33 → P26`

![case_027: map of POIs and opening hours per day](cases/case_027.svg)

### case_028

5 days · 40 POIs · 2 ordering rules · max leg 29 min · min rest 81 min · window 40 windows · rules: `P17 → P20`, `P33 → P26`

![case_028: map of POIs and opening hours per day](cases/case_028.svg)

## Bridge

case_040–case_049. Hard cases loosened by spare minutes that shrink case by case (see [SCHEMA.md](SCHEMA.md#3-current-cases)).

### case_040

5 days · 40 POIs · 1 ordering rule · max leg 30 min · min rest 5 min · window 09:00–17:25 · rules: `P24 → P25`

![case_040: map of POIs and opening hours per day](cases/case_040.svg)

### case_041

5 days · 40 POIs · 1 ordering rule · max leg 23 min · min rest 18 min · window 09:00–17:42 · rules: `P1 → P21`

![case_041: map of POIs and opening hours per day](cases/case_041.svg)

### case_042

5 days · 40 POIs · 1 ordering rule · max leg 22 min · min rest 22 min · window 09:00–17:00 · rules: `P15 → P10`

![case_042: map of POIs and opening hours per day](cases/case_042.svg)

### case_043

5 days · 40 POIs · 1 ordering rule · max leg 23 min · min rest 37 min · window 09:00–17:13 · rules: `P28 → P39`

![case_043: map of POIs and opening hours per day](cases/case_043.svg)

### case_044

5 days · 40 POIs · 2 ordering rules · max leg 22 min · min rest 28 min · window 09:00–17:36 · rules: `P19 → P1`, `P28 → P34`

![case_044: map of POIs and opening hours per day](cases/case_044.svg)

### case_045

5 days · 40 POIs · 2 ordering rules · max leg 20 min · min rest 31 min · window 09:00–17:03 · rules: `P24 → P23`, `P17 → P29`

![case_045: map of POIs and opening hours per day](cases/case_045.svg)

### case_046

5 days · 40 POIs · 2 ordering rules · max leg 18 min · min rest 35 min · window 09:00–17:28 · rules: `P34 → P9`, `P8 → P24`

![case_046: map of POIs and opening hours per day](cases/case_046.svg)

### case_047

5 days · 40 POIs · 3 ordering rules · max leg 20 min · min rest 35 min · window 09:00–17:08 · rules: `P34 → P12`, `P24 → P20`, `P10 → P31`

![case_047: map of POIs and opening hours per day](cases/case_047.svg)

### case_048

5 days · 40 POIs · 3 ordering rules · max leg 18 min · min rest 39 min · window 09:00–16:42 · rules: `P11 → P26`, `P8 → P23`, `P29 → P17`

![case_048: map of POIs and opening hours per day](cases/case_048.svg)

### case_049

5 days · 40 POIs · 3 ordering rules · max leg 19 min · min rest 32 min · window 09:00–16:17 · rules: `P28 → P27`, `P9 → P40`, `P13 → P38`

![case_049: map of POIs and opening hours per day](cases/case_049.svg)

## Hard

case_050–case_069. Packed tight around a planted plan: 3 ordering rules, a short leg limit, a long rest and an early close.

### case_050

5 days · 40 POIs · 3 ordering rules · max leg 18 min · min rest 46 min · window 09:00–16:48 · rules: `P24 → P23`, `P17 → P29`, `P15 → P24`

![case_050: map of POIs and opening hours per day](cases/case_050.svg)

### case_051

5 days · 40 POIs · 3 ordering rules · max leg 17 min · min rest 58 min · window 09:00–17:02 · rules: `P1 → P21`, `P39 → P20`, `P16 → P20`

![case_051: map of POIs and opening hours per day](cases/case_051.svg)

### case_052

5 days · 40 POIs · 3 ordering rules · max leg 18 min · min rest 60 min · window 09:00–16:46 · rules: `P5 → P3`, `P16 → P24`, `P25 → P32`

![case_052: map of POIs and opening hours per day](cases/case_052.svg)

### case_053

5 days · 40 POIs · 3 ordering rules · max leg 20 min · min rest 64 min · window 09:00–17:04 · rules: `P36 → P20`, `P26 → P22`, `P39 → P1`

![case_053: map of POIs and opening hours per day](cases/case_053.svg)

### case_054

5 days · 40 POIs · 3 ordering rules · max leg 17 min · min rest 47 min · window 09:00–16:34 · rules: `P11 → P26`, `P8 → P23`, `P29 → P17`

![case_054: map of POIs and opening hours per day](cases/case_054.svg)

### case_055

5 days · 40 POIs · 3 ordering rules · max leg 22 min · min rest 49 min · window 09:00–16:35 · rules: `P24 → P25`, `P24 → P37`, `P10 → P9`

![case_055: map of POIs and opening hours per day](cases/case_055.svg)

### case_056

5 days · 40 POIs · 3 ordering rules · max leg 20 min · min rest 58 min · window 09:00–16:46 · rules: `P22 → P19`, `P2 → P6`, `P3 → P37`

![case_056: map of POIs and opening hours per day](cases/case_056.svg)

### case_057

5 days · 40 POIs · 3 ordering rules · max leg 19 min · min rest 45 min · window 09:00–16:58 · rules: `P34 → P12`, `P24 → P20`, `P10 → P31`

![case_057: map of POIs and opening hours per day](cases/case_057.svg)

### case_058

5 days · 40 POIs · 3 ordering rules · max leg 16 min · min rest 67 min · window 09:00–16:52 · rules: `P4 → P20`, `P6 → P31`, `P34 → P14`

![case_058: map of POIs and opening hours per day](cases/case_058.svg)

### case_059

5 days · 40 POIs · 3 ordering rules · max leg 18 min · min rest 38 min · window 09:00–16:11 · rules: `P28 → P27`, `P9 → P40`, `P13 → P38`

![case_059: map of POIs and opening hours per day](cases/case_059.svg)

### case_060

5 days · 40 POIs · 3 ordering rules · max leg 22 min · min rest 54 min · window 09:00–17:12 · rules: `P33 → P12`, `P37 → P2`, `P16 → P10`

![case_060: map of POIs and opening hours per day](cases/case_060.svg)

### case_061

5 days · 40 POIs · 3 ordering rules · max leg 22 min · min rest 39 min · window 09:00–17:11 · rules: `P18 → P27`, `P29 → P36`, `P38 → P10`

![case_061: map of POIs and opening hours per day](cases/case_061.svg)

### case_062

5 days · 40 POIs · 3 ordering rules · max leg 16 min · min rest 47 min · window 09:00–17:16 · rules: `P34 → P9`, `P8 → P24`, `P15 → P16`

![case_062: map of POIs and opening hours per day](cases/case_062.svg)

### case_063

5 days · 40 POIs · 3 ordering rules · max leg 17 min · min rest 53 min · window 09:00–16:29 · rules: `P15 → P10`, `P29 → P16`, `P15 → P23`

![case_063: map of POIs and opening hours per day](cases/case_063.svg)

### case_064

5 days · 40 POIs · 3 ordering rules · max leg 20 min · min rest 41 min · window 09:00–16:46 · rules: `P40 → P14`, `P24 → P10`, `P8 → P25`

![case_064: map of POIs and opening hours per day](cases/case_064.svg)

### case_065

5 days · 40 POIs · 3 ordering rules · max leg 19 min · min rest 67 min · window 09:00–16:59 · rules: `P30 → P8`, `P9 → P12`, `P11 → P38`

![case_065: map of POIs and opening hours per day](cases/case_065.svg)

### case_066

5 days · 40 POIs · 3 ordering rules · max leg 19 min · min rest 74 min · window 09:00–16:38 · rules: `P32 → P16`, `P12 → P34`, `P5 → P3`

![case_066: map of POIs and opening hours per day](cases/case_066.svg)

### case_067

5 days · 40 POIs · 3 ordering rules · max leg 19 min · min rest 47 min · window 09:00–17:17 · rules: `P19 → P1`, `P28 → P34`, `P19 → P6`

![case_067: map of POIs and opening hours per day](cases/case_067.svg)

### case_068

5 days · 40 POIs · 3 ordering rules · max leg 19 min · min rest 62 min · window 09:00–16:48 · rules: `P28 → P39`, `P30 → P34`, `P19 → P29`

![case_068: map of POIs and opening hours per day](cases/case_068.svg)

### case_069

5 days · 40 POIs · 3 ordering rules · max leg 21 min · min rest 53 min · window 09:00–17:09 · rules: `P24 → P21`, `P2 → P13`, `P14 → P25`

![case_069: map of POIs and opening hours per day](cases/case_069.svg)

## Impossible

impossible_001–impossible_016. Smaller cases (1 to 3 days) with one planted conflict each; [IMPOSSIBLE.md](IMPOSSIBLE.md) explains each conflict.

### impossible_001

1 day · 10 POIs · 0 ordering rules · max leg off · min rest off · window 9 windows · rules: none

![impossible_001: map of POIs and opening hours per day](cases/impossible_001.svg)

### impossible_002

2 days · 15 POIs · 0 ordering rules · max leg off · min rest off · window 14 windows · rules: none

![impossible_002: map of POIs and opening hours per day](cases/impossible_002.svg)

### impossible_003

3 days · 24 POIs · 1 ordering rule · max leg 26 min · min rest off · window 24 windows · rules: `P12 → P18`

![impossible_003: map of POIs and opening hours per day](cases/impossible_003.svg)

### impossible_004

1 day · 15 POIs · 2 ordering rules · max leg 29 min · min rest 147 min · window 15 windows · rules: `P10 → P9`, `P11 → P12`

![impossible_004: map of POIs and opening hours per day](cases/impossible_004.svg)

### impossible_005

1 day · 10 POIs · 0 ordering rules · max leg off · min rest off · window 9 windows · rules: none

![impossible_005: map of POIs and opening hours per day](cases/impossible_005.svg)

### impossible_006

2 days · 15 POIs · 0 ordering rules · max leg off · min rest off · window 14 windows · rules: none

![impossible_006: map of POIs and opening hours per day](cases/impossible_006.svg)

### impossible_007

3 days · 24 POIs · 0 ordering rules · max leg off · min rest off · window 23 windows · rules: none

![impossible_007: map of POIs and opening hours per day](cases/impossible_007.svg)

### impossible_008

3 days · 24 POIs · 3 ordering rules · max leg 26 min · min rest 104 min · window 23 windows · rules: `P19 → P18`, `P13 → P11`, `P22 → P6`

![impossible_008: map of POIs and opening hours per day](cases/impossible_008.svg)

### impossible_009

1 day · 10 POIs · 3 ordering rules · max leg off · min rest off · window 10 windows · rules: `P10 → P9`, `P4 → P7`, `P1 → P2`

![impossible_009: map of POIs and opening hours per day](cases/impossible_009.svg)

### impossible_010

2 days · 15 POIs · 2 ordering rules · max leg off · min rest off · window 14 windows · rules: `P1 → P11`, `P2 → P3`

![impossible_010: map of POIs and opening hours per day](cases/impossible_010.svg)

### impossible_011

3 days · 24 POIs · 5 ordering rules · max leg 27 min · min rest off · window 23 windows · rules: `P14 → P8`, `P16 → P9`, `P22 → P14`, `P1 → P2`, `P2 → P3`

![impossible_011: map of POIs and opening hours per day](cases/impossible_011.svg)

### impossible_012

2 days · 15 POIs · 5 ordering rules · max leg 20 min · min rest 89 min · window 15 windows · rules: `P11 → P1`, `P10 → P5`, `P9 → P1`, `P2 → P3`, `P3 → P2`

![impossible_012: map of POIs and opening hours per day](cases/impossible_012.svg)

### impossible_013

1 day · 15 POIs · 0 ordering rules · max leg off · min rest off · window 00:00–24:00 · rules: none

![impossible_013: map of POIs and opening hours per day](cases/impossible_013.svg)

### impossible_014

1 day · 15 POIs · 3 ordering rules · max leg off · min rest off · window 00:00–24:00 · rules: `P7 → P15`, `P13 → P6`, `P10 → P13`

![impossible_014: map of POIs and opening hours per day](cases/impossible_014.svg)

### impossible_015

2 days · 15 POIs · 0 ordering rules · max leg off · min rest off · window 10 windows · rules: none

![impossible_015: map of POIs and opening hours per day](cases/impossible_015.svg)

### impossible_016

3 days · 24 POIs · 1 ordering rule · max leg off · min rest off · window 00:00–24:00 · rules: `P11 → P24`

![impossible_016: map of POIs and opening hours per day](cases/impossible_016.svg)
