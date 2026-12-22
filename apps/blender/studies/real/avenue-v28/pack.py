"""Create a local subset of a verified release. Never modify the public ZIP."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from tempfile import TemporaryDirectory

here=Path(__file__).resolve().parent
proof=json.loads((here/'verification.json').read_text(encoding='utf8'))
assets=here.parents[4]/'packages/assets'
ids={row['id']:row['restoredSHA256'] for row in proof['blender']['buildings']}
assert proof['version']==28 and len(ids)==8 and not set(ids).intersection(proof['blender']['held'])
full=assets/'Gwacheon-buildings.zip'
assert sha256(full.read_bytes()).hexdigest()==proof['gis']['sha256'][full.name]
output=here/'Gwacheon-v28-8.zip'
with TemporaryDirectory(dir=here) as workspace, ZipFile(full) as original:
    head,*rows=csv.reader(StringIO(original.read('목록.csv').decode('utf-8-sig')))
    rows=[r for r in rows if r[0] in ids]
    assert len(rows)==len(ids) and {r[0] for r in rows}==ids.keys()
    data=StringIO()
    csv.writer(data).writerows([head,*rows])
    textures=json.loads(original.read('textures.json'))
    selected={k:textures[k] for k in ids}
    maps=sorted({'pbr/'+n for files in selected.values() for n in files})
    assert all(Path(n).parent==Path('pbr') for n in maps)
    entries={r[7]:r[0] for r in rows}
    assert all(Path(name).name==name and name.endswith('.blend') for name in entries)
    temp=Path(workspace)/output.name
    with ZipFile(temp,'x',compression=ZIP_STORED) as z:
        z.writestr('목록.csv',data.getvalue().encode('utf-8-sig'))
        z.writestr('textures.json',json.dumps(selected,sort_keys=True))
        for name in [*entries,*maps]:
            z.writestr(name,original.read(name))
    with ZipFile(output if output.exists() else temp) as z:
        assert not z.testzip() and len(z.namelist())==len(entries)+len(maps)+2
        assert json.loads(z.read('textures.json'))==selected
        assert z.read('목록.csv')==data.getvalue().encode('utf-8-sig')
        for name,k in entries.items():
            assert sha256(z.read(name)).hexdigest()==ids[k]
            assert z.read(name)==(assets/'dist/buildings'/(k+'.blend')).read_bytes()
        for name in maps:
            assert z.read(name)==(assets/name).read_bytes()
    if not output.exists():temp.rename(output)
    print(output.name,len(ids),'models',len(maps),'textures',output.stat().st_size,sha256(output.read_bytes()).hexdigest())
