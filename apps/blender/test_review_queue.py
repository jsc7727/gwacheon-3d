"""Exercise ordering and evidence invalidation on temporary, synthetic files."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from unittest.mock import patch
import review_status as review
from pack_drafts import select_pending


class HandoffTest(TestCase):
    def setUp(self):
        self.records=[
            dict(id='B_1', batch='old', status='approved'),
            dict(id='B_2', batch='new', status='pending'),
            dict(id='B_3', batch='new', status='pending'),
        ]
        self.views=[dict(id=r['id'],status=r['status'],order=i)
                    for i,r in enumerate(self.records,1)]
        self.views[0]['publishedVersion']='v13'

    def test_only_selected_pending_batch_in_queue_order(self):
        selected,views=select_pending(self.records,self.views,['new'])
        self.assertEqual(selected,self.records[1:])
        self.assertEqual(views,self.views[1:])
        self.assertEqual([v['order'] for v in self.views],[1,2,3])

    def test_mixed_unknown_or_partly_reviewed_batch(self):
        for names in ([],['old'],['new','old'],['new','typo']):
            with self.subTest(names=names), self.assertRaises(ValueError):
                select_pending(self.records,self.views,names)
        for status in ('held','approved'):
            self.records[2]['status']=status
            with self.subTest(status=status), self.assertRaises(ValueError):
                select_pending(self.records,self.views,['new'])

    def test_mismatched_catalog(self):
        for views in (self.views[:-1],self.views[::-1],self.views+[self.views[-1]],
                      [*self.views[:2],dict(self.views[-1],status='held')],
                      [*self.views[:2],dict(self.views[-1],publishedVersion='v13')]):
            with self.subTest(views=views), self.assertRaises(ValueError):
                select_pending(self.records,views,['new'])

class QueueTest(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        folder=self.folder=root/'sample'/'r2'
        folder.mkdir(parents=True)
        ids=['B_1','B_2']
        spec={'sources':[['x','y',ids]]}
        self.enterContext(patch.object(review,'QUEUE',root))
        self.enterContext(patch.object(review,'batches',return_value={'sample':spec}))
        self.city=folder/'district.blend'
        self.city.write_bytes(b'test')
        entries=[]
        for key in ids:
            out=folder/(key+'.blend')
            out.write_text(key)
            entries.append(dict(id=key,status='pending',file=out.name,sha256=review.sha(out)))
        (folder/'queue.json').write_text(json.dumps(dict(batch='sample',recipe=spec,entries=entries,inputs={},
                                                       districtSHA256=review.sha(self.city))))
        (folder.parent/'r3').mkdir()
        self.image=folder/'renders/B_1/front.png'
        self.image.parent.mkdir(parents=True)
        self.image.write_bytes(b'for hash test')

    def test_deferred(self):
        self.assertEqual([r['id'] for r in review.rows(True)],['B_1','B_2'])
        with self.assertRaises(ValueError):review.approved_source('sample',{'B_1'})
        with self.assertRaises(ValueError):review.record('B_2','held','skip',[])
        with self.assertRaises(ValueError):review.record('B_1','approved','no images',[])
        self.assertFalse((self.folder/'decisions').exists())

    def test_decision_is_bound_to_the_files(self):
        review.record('B_1','approved','checked',[self.image])
        self.assertEqual(review.approved_source('sample',{'B_1'}),self.city)
        review.record('B_2','held','incomplete',[])
        with self.assertRaises(ValueError):review.approved_source('sample',{'B_1','B_2'})
        self.image.write_bytes(b'changed')
        with self.assertRaises(ValueError):review.approved_source('sample',{'B_1'})

    def test_changed_file(self):
        (self.folder/'B_1.blend').write_text('edited')
        with self.assertRaises(ValueError):list(review.rows(True))

if __name__=='__main__':main()
