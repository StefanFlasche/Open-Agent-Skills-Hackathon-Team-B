# Geography

The administrative structure of Kirmi City and the two boundary files.

[[_TOC_]]

## Structure

Kirmi City has **5 health zones**, each made of **6 wards**, 30 wards in all. Every ward belongs to exactly one zone, and the ward-to-zone mapping is consistent across every sheet and both boundary files.

| Health zone | Population | Area (km²) | Wards |
|---|---|---|---|
| Lifelo | 184,300 | 218.9 | Dabel, Feka, Lilo, Mimo, Ostsa, Torve |
| Mita | 184,700 | 304.6 | Anrentor, Barko, Ilvelko, Koli, Sakari, Vami |
| Ostan | 185,800 | 220.3 | Dateri, Feostfe, Feumlo, Tabar, Veil, Velbelfe |
| Renna | 134,800 | 154.8 | Lira, Nosbelli, Nosmi, Renlo, Sanos, Vakir |
| Renren | 168,300 | 267.9 | Dukir, Kopolko, Marte, Pollitor, Umanve, Zenmisa |
| **Kirmi City** | **857,900** | **1,166.5** | |

## Wards

| Ward | Health zone | Population | Area (km²) | People per km² |
|---|---|---|---|---|
| Ilvelko | Mita | 83,900 | 50.09 | 1,675 |
| Mimo | Lifelo | 69,800 | 37.54 | 1,859 |
| Kopolko | Renren | 63,600 | 49.40 | 1,287 |
| Feostfe | Ostan | 55,600 | 39.63 | 1,403 |
| Dabel | Lifelo | 53,100 | 61.03 | 870 |
| Lira | Renna | 52,000 | 40.07 | 1,298 |
| Anrentor | Mita | 39,400 | 36.47 | 1,080 |
| Ostsa | Lifelo | 38,800 | 45.71 | 849 |
| Vakir | Renna | 34,700 | 25.92 | 1,339 |
| Veil | Ostan | 33,700 | 20.24 | 1,665 |
| Dukir | Renren | 32,500 | 31.49 | 1,032 |
| Tabar | Ostan | 31,700 | 18.72 | 1,693 |
| Barko | Mita | 30,400 | 63.97 | 475 |
| Umanve | Renren | 30,200 | 41.09 | 735 |
| Velbelfe | Ostan | 28,900 | 23.88 | 1,210 |
| Feumlo | Ostan | 24,600 | 31.37 | 784 |
| Sanos | Renna | 24,500 | 35.04 | 699 |
| Marte | Renren | 19,800 | 37.40 | 529 |
| Sakari | Mita | 15,400 | 60.42 | 255 |
| Lilo | Lifelo | 13,900 | 41.55 | 335 |
| Pollitor | Renren | 11,600 | 22.61 | 513 |
| Dateri | Ostan | 11,300 | 20.95 | 539 |
| Zenmisa | Renren | 10,600 | 36.96 | 287 |
| Renlo | Renna | 9,900 | 62.08 | 159 |
| Vami | Mita | 8,800 | 45.28 | 194 |
| Nosbelli | Renna | 7,700 | 31.12 | 247 |
| Torve | Lifelo | 7,400 | 60.84 | 122 |
| Koli | Mita | 6,800 | 48.34 | 141 |
| Nosmi | Renna | 6,000 | 26.09 | 230 |
| Feka | Lifelo | 1,300 | 21.21 | 61 |

Ward sizes are very unequal. The six largest wards hold 44% of the population; the seven smallest, each under 10,000 people, hold 5.6%. Any ward ranking by rate will be dominated by small-number noise at the bottom of this table.

## Boundary files

| | `areas.geojson` | `health_zones.geojson` |
|---|---|---|
| Features | 30 wards | 5 health zones |
| Geometry | MultiPolygon (all 30) | Polygon (4), MultiPolygon (1) |
| Properties | `ward`, `population`, `area_km2`, `health_zone` | `health_zone`, `population`, `area_km2` |
| Coordinate system | CRS84 (longitude, latitude in degrees) | CRS84 |
| Size | 111 KB, 2,449 vertices | 60 KB, 1,380 vertices |

Both files exist in `raw/` and `processed/`, and the two copies of each are byte-identical.

### Things to know before mapping

- **The coordinates are fictional.** The city sits around longitude 0, latitude 0 (from about −0.24 to 0.19 east-west and −0.19 to 0.22 north-south). **Do not add a basemap**: real-world tiles would show open ocean off West Africa. Draw the polygons on a plain background.
- **Wards are MultiPolygons.** Use a library that handles multi-part geometries; do not assume one ring per ward.
- **Join on `ward` or `health_zone`.** Names match the workbook exactly, including capitalisation.
- **`population` is stored as a decimal number** (for example `39400.0`). It equals the ward total from the `population` sheet.
- **Hospital locations** are in the `facilities` sheet, not in the boundary files, and their coordinates are stored as text.
- At this latitude one degree is about 111 km in both directions, so plotting longitude and latitude directly gives an undistorted map. The city spans roughly 48 km by 45 km.

### Suggested maps for a SitRep

| Map | Data |
|---|---|
| Cumulative confirmed cases per 100,000 by ward | Line list + population |
| Confirmed cases in the last 7 days by ward | Line list, by reporting date |
| Vaccination coverage by ward | Vaccinations + population |
| Investigation rate by ward | Alerts |

Health zone outlines over the ward map help readers orient themselves. Label wards sparingly: 30 labels on a small map are unreadable.
