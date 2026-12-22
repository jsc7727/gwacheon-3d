"""Extract Galhyeon and Munwon register fields plus the reviewed Wonmun 310 title."""
import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = ('id','street','main','sub','title','unit','height','floors','area','dong','lot','lotSub','block','plot')
INDICES = (0,17,20,21,7,22,42,43,25,9,11,12,14,15)
WONMUN_310 = '11081100173224'


def city_titles(path):
    """Read the same pinned public archive for both extracts."""
    review = json.loads((ROOT/'height-review.json').read_text(encoding='utf-8'))
    expected = review['sources']['register']['sha256']
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
            raise ValueError('Unexpected title register version')
    with zipfile.ZipFile(path) as archive, archive.open('mart_djy_03.txt') as stream:
        for line in stream:
            if b'|41290|' in line:
                row = line.decode('utf-8').rstrip('\r\n').split('|')
                if row[8] == '41290':
                    yield row


def extract(titles):
    rows, extra = [], []
    for row in titles:
        if row[9] in ('10300','10200'):
            rows.append([row[i] for i in INDICES])
        elif row[9] == '10800' and row[0] == WONMUN_310:
            extra.append([row[i] for i in INDICES])
    if len(extra) != 1:
        raise ValueError('Expected exactly one Wonmun 310 title')
    # Keep the previous two-dong extract intact, including its original order.
    return rows + extra


if __name__ == '__main__':
    records = extract(city_titles(Path(sys.argv[1])))
    with (ROOT/'source/register.csv').open('w', encoding='utf-8', newline='') as target:
        writer = csv.writer(target, lineterminator='\n')
        writer.writerow(FIELDS)
        writer.writerows(records)
