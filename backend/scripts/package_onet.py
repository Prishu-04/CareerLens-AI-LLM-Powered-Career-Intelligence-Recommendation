"""Run from backend after occupations.py. Only pack verified public derivatives."""

import csv
import gzip
import io
import json
from hashlib import sha256
from pathlib import Path

from occupations import BASE, CODE, HASHES, OUT, ratings, source, write_json


def main() -> None:
    report = json.loads(Path('evaluation/occupations-31-1.json').read_bytes())
    if (report['source'], report['license'], report['sha256']) != (BASE, 'CC BY 4.0', HASHES):
        raise ValueError('Unrecognized provenance')
    occupations = {row[CODE]: row for row in source('occupation_data')}
    list(source('related_occupations'))  # source verifies the pinned bytes before parsing
    rows = sorted(ratings(occupations))
    codes = {row[0] for row in rows}
    files = {name: (OUT / 'public' / name).read_bytes() for name in ('catalog.json', 'ratings.csv')}
    catalog = json.loads(files['catalog.json'])
    expected = io.StringIO(newline='')
    writer = csv.writer(expected, lineterminator='\n')
    writer.writerow('soc element_id domain element importance date source split'.split())
    writer.writerows(rows)
    if (not rows or set(catalog) != codes or files['ratings.csv'] != expected.getvalue().encode()
            or sha256(files['ratings.csv']).hexdigest() != report['ratings_sha256']
            or (len(rows), len(codes)) != (report['ratings'], report['occupations'])):
        raise ValueError('Rebuild the O*NET derivatives')
    for code, item in catalog.items():
        if (item['title'] != occupations[code]['Title']
                or item['description'] != occupations[code]['Description']
                or not set(item['matches']) <= codes):
            raise ValueError('Inconsistent occupation')
    destination = Path('../frontend/onet')
    destination.mkdir(exist_ok=True)
    for name, data in files.items():
        (destination / (name + '.gz')).write_bytes(gzip.compress(data, mtime=0))
    write_json(destination / 'manifest.json', dict(
        source=BASE, license=report['license'], inputs=HASHES, occupations=len(codes),
        ratings=len(rows), sha256={k: sha256(v).hexdigest() for k, v in files.items()},
    ))
    print(len(codes), 'occupations,', len(rows), 'ratings verified')


if __name__ == '__main__':
    main()
