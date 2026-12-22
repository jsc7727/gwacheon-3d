"""Read a held roof trial into a separate Blender scene. Never modify r2 or the map."""
from pathlib import Path
from importlib.util import module_from_spec,spec_from_file_location
import json,sys

HERE=Path(__file__).resolve().parent
spec=spec_from_file_location('isolated_study',HERE.parent/'foothills-review/standalone.py')
study=module_from_spec(spec)
spec.loader.exec_module(study)
study.GROUP=study.BASE/'review-queue/20261216-avenue'
# Relative ENU views in metres. These images are for the envelope and signs
# only. They do not determine ground clearance or the neighbouring sightlines.
VIEWS={
    'B_14192':{
        'street':((3,19,3.45),(0,0,2.15),39),
        'number':((1,12,1.9),(0,4,1.66),32),
        'gable':((17,11,6),(0,0,2.24),40),
        'roof':((-11,3,22),(0,0,2.2),39),
        'rear':((-12,-15,6.5),(0,0,2.27),38)},
    'B_3113':{
        'street':((14,24,5.45),(0,0,5),38),
        'sign':((11,16,6.2),(3,6,6.94),32),
        'side':((25,-16,10),(0,0,5),30),
        'roof':((7,14,36),(0,0,5),32),
        'rear':((-18,-22,9),(0,0,5),30)}
}

def build(key,version):
    if key not in VIEWS:raise ValueError(key)
    root=study.GROUP/'refinements'/key
    info=study.read(root/'inspection.json')
    assert info['source']=='20261216-avenue/r2' and info['approved'] is False and info['applied'] is False
    assert info['buildingId']==key and info['estimate'] is True
    p,=root.glob('*.glb')
    assert p.name.startswith(key+'-')
    stem=p.stem[len(key)+1:]
    study.STUDIES={key:(stem,info['checks']['triangles'],VIEWS[key])}
    study.build(key,version)
    folder=root/version
    data=dict(script=study.digest(Path(__file__)),inputRecord=study.digest(root/'inspection.json'),
              verification=study.digest(folder/'verification.json'),approved=False,applied=False)
    (folder/'inputs.json').write_text(json.dumps(data,indent=2)+'\n')

if __name__=='__main__':build(*sys.argv[sys.argv.index('--')+1:])
