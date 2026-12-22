"""과천대로6나길 동쪽 6동의 사본, 판독 자료와 판정 렌더를 대조한다."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'nagil-review'))
from nagil_gallery import run


if __name__ == '__main__':
    run(HERE, '20261216-nagil-east', '과천대로6나길 동쪽 6동', {
        'B_13332': '과천대로6나길 151', 'B_13871': '과천대로6나길 152',
        'B_13311': '과천대로6나길 154', 'B_12678': '과천대로6나길 156 · 동명다온',
        'B_13271': '과천대로6나길 169 · 갈현 써밋 빌', 'B_12914': '과천대로6나길 171',
    }, {
        'r1': '51c2e7ccea492a37144d1f1e6f886530a039b522bc6114bb3b37a6796573e4d4',
        'r2': '6833c5898b333a74d641aee0801a934b9b96de746fbb5f0c8da802c182e1590f',
    }, __doc__)
