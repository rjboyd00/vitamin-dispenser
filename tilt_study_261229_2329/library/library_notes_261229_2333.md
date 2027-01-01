# Registry geometry and provenance

The [archived Korean pill identification workbook](https://github.com/SWproject-syu/capstone-2023-medication-grain-identification-data/blob/ad5d87d2fdeccda23d25c66a86ba9d5c4be053b4/docs/OpenData_PotOpenTabletIdntfc20230319.xls) is dated March 19, 2023. It is a third-party mirror of an export in the format of the [Ministry of Food and Drug Safety identification registry](https://www.data.go.kr/data/15057639/openapi.do). The ministry's current public service requires a key. This study uses the archived copy and makes no claim that these records remain current.

Run [the extraction script](extract_mfds_261229_2332.py) with Python 3.11 or newer and its standard library to rebuild the [dimension table](pills_261229_2332.csv). The script checks the pinned binary digest and parses the actual worksheet, whose reported worksheet range only covers cell A1. It downloads the pinned copy if the original local file is absent. No photographs or business contact data are needed.

The three numeric columns are the workbook's major axis, minor axis, and thickness in millimeters. The [Korean registration record for the 50 mg sertraline example](https://pharm.or.kr/search/drugidfy/show.asp?idx=1354) explicitly labels all three axes in millimeters and gives the same 10.3 × 4.3 × 3.2 dimensions as row 2116. The workbook contains no per-piece measurement uncertainty, surface friction, mass, or detailed three-dimensional contours. These entries are reported dimensions from the Korean market. A different market, manufacturer, or production date can have different geometry.

## Screening

The table contains every one of the 25,041 data rows and preserves the worksheet row and product number. Some product numbers refer to several geometries. For example, 201706587 has seven records. Counting one row per product number would discard some of that variation.

| First applicable rule | Excluded rows |
|---|---:|
| Missing or unsupported dosage form | 153 |
| At least one missing or nonnumeric dimension | 143 |
| Outside 3–32 mm long, 2–22 mm wide, or 1–15 mm thick | 30 |
| Width or thickness greater than reported major axis | 13 |
| Round label with major axis over 1.05 times the minor axis | 13 |

These broad plausibility cutoffs are judgment calls. Missing numbers are blank. No thickness is imputed. The original shape field maps to 11 English categories. The dosage form code is interpreted separately as tablet, hard capsule, softgel, unspecified capsule, or other. The script lists the exact Korean label tests. The term oblong translates 장방형, which describes a class of elongated outlines with variable end curvature.

The 24,689 rows passing this first screen represent 24,676 distinct product numbers, 13,134 distinct combinations of shape, form, and all dimensions, or 13,010 combinations ignoring dosage form. They include 19,326 tablet records, 3,360 hard capsule records, 1,657 softgel records, and 346 other capsule records. Of these, 473 have an unspecified outline. Dosage form and outline are separate fields.

The minor axis and thickness retain their original labels even when thickness exceeds width. This occurs in 2,961 rows, including 2,469 hard capsules. In 94 rows thickness is over 1.3 times the width. Some such entries look implausible. A record passing this broad check can still be unsuitable for a specific model. Geometry coverage counts depend on further selection and cannot be interpreted as the fraction of prescriptions or supplement purchases in any market.

## Cross-market examples

The following entries use the [same archived workbook](https://github.com/SWproject-syu/capstone-2023-medication-grain-identification-data/blob/ad5d87d2fdeccda23d25c66a86ba9d5c4be053b4/docs/OpenData_PotOpenTabletIdntfc20230319.xls) and identify shapes only. Brand or strength alone is insufficient to select a drum.

| Worksheet row | Product number | Korean-market example | Outline | Length × width × thickness in mm |
|---:|---:|---|---|---|
| 12255 | 201310307 | Forxiga 5 mg | Round | 7 × 7 × 3 |
| 12256 | 201310308 | Forxiga 10 mg | Diamond | 11 × 8 × 3 |
| 8510 | 200410337 | Ezetrol | Oblong | 8 × 4 × 3 |
| 2116 | 200511068 | Zoloft 50 mg | Oblong | 10.3 × 4.3 × 3.2 |
| 590 | 201007672 | Zoloft 100 mg | Oblong | 13.26 × 5.38 × 4.31 |
