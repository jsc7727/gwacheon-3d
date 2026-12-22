"""Subset an OFL Noto Sans KR Bold static TTF for one batch without changing released type."""
from pathlib import Path
import argparse
import json
import ast
import os
from fontTools.ttLib import TTFont
from fontTools import subset
from draft_queue import ROOT,QUEUE,GIS,batches,sha

def build(batch,source):
    existing=TTFont(ROOT/'fonts/GwacheonSigns.ttf')
    full=TTFont(source,recalcTimestamp=False)
    if 'Noto Sans KR' not in full['name'].getDebugName(1):
        raise ValueError('Use Noto Sans KR')
    cmap=full.getBestCmap()
    selected=set(existing.getBestCmap())
    for cp,old in existing.getBestCmap().items():
        if existing['glyf'][old].getCoordinates(existing['glyf'])[0]!=full['glyf'][cmap[cp]].getCoordinates(full['glyf'])[0]:
            raise ValueError('Changed original outline '+chr(cp))
    for module,doc,keys in batches()[batch]['sources']:
        rows=json.loads((GIS/(doc+'-review.json')).read_text())
        if set(keys)!=set(rows):raise ValueError('Inconsistent IDs in '+doc)
        for row in rows.values():selected.update(map(ord,row['sign']))
        # Include secondary labels written directly in the building module.
        for part in ast.walk(ast.parse((ROOT/(module+'.py')).read_text())):
            if isinstance(part,ast.Constant) and isinstance(part.value,str) and len(part.value)<55:
                selected.update(ord(c) for c in part.value if ord(c) in cmap and not c.isspace())
    # FontTools includes the Unicode mirrored partner for the parking
    # chevrons. Include both sides explicitly so cmap equality stays strict.
    if selected.intersection(map(ord,'<>')):
        selected.update(map(ord,'<>'))
    if not selected<=cmap.keys():raise ValueError('Missing glyphs '+str(selected-cmap.keys()))
    sub=subset.Subsetter()
    sub.populate(unicodes=selected)
    sub.subset(full)
    folder=QUEUE/batch
    folder.mkdir(exist_ok=True)
    file=folder/'GwacheonSigns.ttf'
    tmp=folder/'GwacheonSigns.tmp'
    full.save(tmp)
    if set(TTFont(tmp).getBestCmap())!=selected:raise ValueError('Incomplete font')
    os.replace(tmp,file)
    print(batch,len(selected),'glyphs',sha(file))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('batch',choices=batches().keys())
    p.add_argument('source',type=Path)
    args=p.parse_args()
    build(args.batch,args.source)
