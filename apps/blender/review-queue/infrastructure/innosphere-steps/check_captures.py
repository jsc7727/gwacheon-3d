"""Optional read-only check against local source images, which are not redistributed."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path

from PIL import Image
import numpy as np


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roadview',type=Path)
    parser.add_argument('association',type=Path)
    args=parser.parse_args()
    evidence=json.loads(Path(__file__).with_name('observations.json').read_text())
    scan=evidence['scan']
    for name,record in evidence['files'].items():
        assert Path(name).name==name
        path=(args.association if name.startswith('kifa') else args.roadview)/name
        with path.open('rb') as f:
            assert file_digest(f,'sha256').hexdigest()==record['sha256'],name
        if name==scan['file']:
            with Image.open(path) as image:
                angles=evidence['plane']
                assert image.size==(angles['width'],angles['height'])
                start=scan['yStart']
                end=start+len(scan['rowMedian'])
                pixels=np.asarray(image)[start:end,scan['xStart']:scan['xEndExclusive']]
                values=np.median(pixels.mean(axis=2),axis=1).round().astype(int)
                assert values.tolist()==scan['rowMedian']
    print('B_13192 | image hashes',len(evidence['files']),'| scanned rows',len(scan['rowMedian']))


if __name__=='__main__':
    main()
