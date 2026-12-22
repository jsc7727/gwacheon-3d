"""Keep original fixture coordinates. Only reviewed road conflicts are hidden."""
import json
from pathlib import Path

REVIEW = json.loads(Path(__file__).with_name('fixture-review.json').read_text(encoding='utf-8'))
if REVIEW['crs'] != 'EPSG:5186' or REVIEW['origin'] != [198450,534750]:
    raise ValueError('Unexpected fixture review frame')

_ORIGINAL = {}
_HELD = {}
for kind, rows in REVIEW['inventory'].items():
    registry = {i:(x,y) for i,x,y in rows}
    held = frozenset(REVIEW['omitted'][kind])
    counts = REVIEW['summary'][kind]
    if len(registry) != len(rows) or len(registry) != counts['source']:
        raise ValueError(f'Incomplete or duplicate positions in {kind} review')
    if not held <= registry.keys() or len(held) != counts['held']:
        raise ValueError(f'Invalid held positions in {kind} review')
    documented = {row['id'] for row in REVIEW['candidates']
                  if row['kind']==kind and row['reason']!='retain-review'}
    if held!=documented or any(registry.get(row['id'])!=tuple(row['xy'])
                              for row in REVIEW['candidates'] if row['kind']==kind):
        raise ValueError(f'Conflicting ID or coordinate in {kind} review evidence')
    _ORIGINAL[kind], _HELD[kind] = registry, held


def omitted(kind: str, row: dict) -> bool:
    """Validate every ID and original millimetre XY, including retained points."""
    if kind not in _ORIGINAL:
        raise ValueError(f'Unsupported street fixture type: {kind}')
    identifier = row.get('id')
    expected = _ORIGINAL[kind].get(identifier)
    point = row.get('xy')
    if expected is None or not isinstance(point,(tuple,list)) or tuple(point) != expected:
        raise ValueError(f'Review changed {kind} ID or XY: {identifier} expected {expected}, got {row.get("xy")}')
    return identifier in _HELD[kind]
