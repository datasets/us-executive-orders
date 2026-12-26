How many executive orders does a president sign, and is Donald Trump's second term different? This dataset lists every numbered executive order since January 1937, more than 6,900 of them, with its signing date, president and title, and counts by year and by president. It is updated weekly from the Federal Register.

## What stands out

- **Trump's second term began with a burst not seen since the Second World War.** He signed 225 executive orders in 2025, more than any president had signed in a year since 1942, and 143 in his first 100 days, against 42 for Joe Biden and 33 in his own first term. The next most in the first 100 days of a term since 1937 was Franklin Roosevelt's 106, after his 1941 inauguration.
- **Presidents had been signing fewer.** Franklin Roosevelt signed about 380 in 1941 alone. Presidents averaged about 70 a year in the 1950s to the 1970s and about 40 a year from the late 1980s to 2024: Barack Obama signed 276 in eight years.
- **First years are often busy.** New presidents reverse their predecessor's orders and set up their own: Biden signed 77 in his first year and 29 in his second. But Kennedy, Nixon, Carter, Reagan and George H. W. Bush all signed more in their second year than their first.

## Data

- `data/orders-by-year.csv`: orders signed each year by each president (two rows in a year when the presidency changed hands).
- `data/orders-by-president.csv`: one row per president (Trump's two terms separately): orders, years in office, orders per year, and the first and last order numbers.
- `data/executive-orders.csv`: every numbered executive order, one row each: number, signing date, year, president, party and title.

A count by signing year differs slightly from counts by publication date, which some sources use. The latest year is incomplete.

## Method

Orders signed before 1994 come from the National Archives' Executive Orders Disposition Tables (one page per year, 1937 to 1993), and orders from 1994 on from the Federal Register API. Each order is assigned to the president in office on its signing date. The tables start on 8 January 1937, so Roosevelt's count starts in the last days of his first term. Orders with letter suffixes (for example 9395-A, mostly 1937 to 1953) count as separate orders; unnumbered documents the Federal Register files as executive orders (corrections and a few other presidential documents, 22 in all) are left out.

Nine of the year pages are no longer served by the National Archives (1953 for Eisenhower, 1962, 1979, 1980, 1982, 1984, 1987, and 1993 for both Bush and Clinton); their 2024 copies in the Internet Archive are used instead, listed in `archive/nara/WAYBACK.txt`. The tables contain a few evident errors, corrected here and explained in the `note` column: five signing dates whose year contradicts both the page and the order's place in the number sequence (the page's year is used), two years missing a digit, one date without a day (the 1st is used), and six orders (one each in 1981, 1983, 1985, 1986, 1988 and 1989) whose heading is missing from the page, so their number is taken as one less than the next entry's.

## Source and licence

Office of the Federal Register, [Federal Register API](https://www.federalregister.gov/developers/documentation/api/v1), executive orders, and National Archives, [Executive Orders Disposition Tables](https://www.archives.gov/federal-register/executive-orders/disposition), first retrieved on 18 December 2026 and archived in `archive/`. The Federal Register list is fetched again every week. Both are works of the US federal government and in the public domain in the United States (17 U.S.C. 105).

## Upkeep

Living, updated weekly. A GitHub Action (`.github/workflows/update.yml`) re-downloads the Federal Register's list of executive orders every Monday, rebuilds the CSVs and commits them when they change, after a data check. The pre-1994 tables are fixed. `scripts/fetch.sh` and `scripts/build.py` rebuild everything from the sources.
