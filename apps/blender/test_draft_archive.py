"""Check a local-only draft handoff without starting a Blender review.

Python 3.14+ with compression.zstd, or uv run --no-project --with zstandard.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse
import csv
import json
import re

from draft_queue import sha

def check(archive):
    try:
        from compression.zstd import ZstdFile
    except ImportError:
        from zstandard import open as ZstdFile
    with ZipFile(archive) as z, TemporaryDirectory() as temp:
        names=z.namelist()
        assert len(set(names))==len(names) and not z.testzip()
        assert all(not Path(p).is_absolute() and '..' not in Path(p).parts for p in names)
        z.extractall(temp)
        root=Path(temp)
        rows=list(csv.DictReader((root/'목록.csv').open(encoding='utf-8-sig',newline='')))
        views=json.loads((root/'views.json').read_text())
        ids={r['지도 ID'] for r in rows}
        assert ids and len(ids)==len(rows)==len(views)
        assert {p for p in names if p.endswith('.blend')}=={key+'.blend' for key in ids}
        assert set(json.loads((root/'obstacles.json').read_text())['buildings'])==ids
        maps={}
        for line in (root/'pbr.sha256').read_text().splitlines():
            expected,name=line.split(maxsplit=1)
            assert name==Path(name).name
            file=root/'pbr'/name
            assert sha(file)==expected, name
            maps[name]=file.read_bytes()
        assert set('pbr/'+n for n in maps)=={p for p in names if p.startswith('pbr/')}
        count=0
        for i,(r,v) in enumerate(zip(rows,views),1):
            key=r['지도 ID']
            assert re.fullmatch('B_[0-9]+',key)
            assert v['id']==key and v['order']==i and r['편집 사본']==v['file']==key+'.blend'
            assert v.get('status','pending')=='pending' and not v.get('publishedVersion')
            assert r['상태']=='검수 대기'
            file=root/v['file']
            assert sha(file)==r['SHA-256']==v['sha256']
            assert v['source'] in names and v['evidence'] in names
            assert key in json.loads((root/v['evidence']).read_text())
            with ZstdFile(file,'rb') as stream:
                data=stream.read()
            assert data.startswith(b'BLENDER') and b'OB'+key.encode()+b'\0' in data,key
            # Image IDs use Blender's IM prefix. Validate the basename in
            # the image block and any further relative/absolute file paths.
            references={n.decode() for n in re.findall(rb'(?:IM|[/\\])([A-Za-z0-9_]+_1k\.jpg)\x00',data)}
            assert references, (key,'no packed PBR references found')
            assert references<=maps.keys(), (key,references-maps.keys())
            # A filename alone isn't proof of self-contained textures.
            for name in references:
                assert maps[name] in data,(key,name,'not packed')
            count+=len(references)
        print(f'{len(ids)} scenes, {len(maps)} PBR files, {count} matching packed texture references, {len(names)} ZIP entries')
        return count

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    check(parser.parse_args().archive)
