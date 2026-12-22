"""Read structural attributes by register ID and verify the three reviewed plots."""
import csv
import json
import sys
from pathlib import Path

from register import ROOT, city_titles


def extract(titles, keys, reviewed):
    result = {}
    for row in titles:
        key = row[0]
        if key not in keys:
            continue
        if key in reviewed:
            # Title categories 0/1 (ordinary/mountain) correspond to PNU 1/2.
            # The compact CSV does not retain this flag or the basement count.
            pnu = row[8] + row[9] + str(int(row[10]) + 1) + row[11] + row[12]
            record = reviewed[key]
            if pnu != record['parcel']['pnu'] or int(row[44]) != record['register']['undergroundFloors']:
                raise ValueError(f'Unexpected parcel or basement count for {key}')
        if key in result:
            raise ValueError(f'Duplicate title {key}')
        result[key] = dict(structure=row[32], use=row[35], roof=row[38], roofDetail=row[39])
    if set(result) != keys or not reviewed.keys() <= keys:
        raise ValueError('Incomplete title extract')
    return result


if __name__ == '__main__':
    with (ROOT/'source/register.csv').open(encoding='utf-8') as f:
        keys = {r['id'] for r in csv.DictReader(f)}
    review = json.loads((ROOT/'height-review.json').read_text(encoding='utf-8'))
    reviewed = {item['register']['id']: item for item in review['candidates'].values()}
    result = extract(city_titles(Path(sys.argv[1])), keys, reviewed)
    (ROOT/'source/structure.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n', encoding='utf-8')
