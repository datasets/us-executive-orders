#!/bin/sh
# Download the sources into archive/: NARA disposition tables (one page per year,
# 1937-1993; three via the Internet Archive) and every executive order in the Federal Register API (1994 on).
set -e
cd "$(dirname "$0")/.."
ua="datahub-commons-refresh/1.0 (+https://github.com/datasets; hello@datahub.io)"
mkdir -p archive/nara
nara=https://www.archives.gov/federal-register/executive-orders
# Years with a change of president have one page per president.
pages="1937 1938 1939 1940 1941 1942 1943 1944 1945-roosevelt 1945-truman 1946 1947 1948 1949 1950 1951 1952 1953-truman
1954 1955 1956 1957 1958 1959 1960 1961-eisenhower 1961-kennedy 1962 1963-kennedy 1963-johnson 1964 1965 1966 1967 1968
1969-johnson 1969-nixon 1970 1971 1972 1973 1974-nixon 1974-ford 1975 1976 1977-ford 1977-carter 1978 1979 1980
1981-carter 1981-reagan 1982 1983 1984 1985 1986 1987 1988 1989-reagan 1989-bush 1990 1991 1992"
# Some pages NARA no longer serves (404 since 2024): use the Internet Archive's
# latest copy of the same page and log it in archive/nara/WAYBACK.txt.
for p in $pages 1953-eisenhower 1993-bush 1993-clinton; do
  [ -s "archive/nara/$p.html" ] && continue
  if ! curl -fsSL --compressed -A "$ua" "$nara/$p.html" -o "archive/nara/$p.html"; then
    snap=$(curl -fsSL --compressed -A "$ua" "https://archive.org/wayback/available?url=archives.gov/federal-register/executive-orders/$p.html" |
      python3 -c "import json,sys; print(json.load(sys.stdin)['archived_snapshots']['closest']['timestamp'])")
    curl -fsSL --compressed -A "$ua" "https://web.archive.org/web/${snap}id_/$nara/$p.html" -o "archive/nara/$p.html"
    echo "$p.html https://web.archive.org/web/$snap/$nara/$p.html" >> archive/nara/WAYBACK.txt
  fi
  sleep 1
done
curl -fsSL --compressed -A "$ua" https://www.archives.gov/federal-register/executive-orders/disposition -o archive/nara/disposition-index.html
fields="fields%5B%5D=executive_order_number&fields%5B%5D=signing_date&fields%5B%5D=publication_date&fields%5B%5D=president&fields%5B%5D=title&fields%5B%5D=document_number&fields%5B%5D=citation&fields%5B%5D=html_url"
url="https://www.federalregister.gov/api/v1/documents.json?conditions%5Bpresidential_document_type%5D=executive_order&conditions%5Btype%5D%5B%5D=PRESDOCU&per_page=1000&order=oldest&$fields"
i=1
while [ -n "$url" ]; do
  curl -fsSL --compressed -A "$ua" "$url" -o "archive/federal-register-$i.json"
  url=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('next_page_url') or '')" "archive/federal-register-$i.json")
  i=$((i+1))
done
