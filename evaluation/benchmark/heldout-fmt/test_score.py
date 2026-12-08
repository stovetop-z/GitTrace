import importlib.util,sqlite3,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('fmt_score',Path(__file__).with_name('score.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ScoreTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name)/'index.sqlite';db=sqlite3.connect(p)
  db.executescript('CREATE TABLE chunks(id INTEGER, filepath TEXT,start_line INTEGER,end_line INTEGER,commit_sha TEXT); CREATE TABLE occurrences(chunk_id INTEGER,commit_sha TEXT,filepath TEXT);')
  db.executemany('insert into chunks values(?,?,?,?,?)',[(1,'a.h',10,20,'display1'),(2,'a.h',10,20,'display2'),(3,'a.h',30,40,'display3')]);db.executemany('insert into occurrences values(?,?,?)',[(1,'old','a.h'),(2,'new','a.h'),(3,'old','a.h')]);db.commit();db.close();self.idx=m.Index(p)
  self.q={'id':'q','kind':'history','units':[{'id':'before','spans':[{'path':'a.h','start_line':15,'end_line':16,'commit':'old'}]},{'id':'after','spans':[{'path':'a.h','start_line':15,'end_line':16,'commit':'new'}]}]};self.c=lambda i,start,end:{'id':str(i),'path':'a.h','start_line':start,'end_line':end,'commit_sha':'display'+str(i)}
 def tearDown(self):self.idx.close();self.tmp.cleanup()
 def test_old_and_new_distinguished_and_required(self):
  x=m.score(self.q,[self.c(1,10,20),self.c(2,10,20)],self.idx);self.assertEqual((x['precision_at_5'],x['recall_at_5'],x['reciprocal_rank'],x['historical_complete_at_5']),(0.4,1.0,1.0,True))
  y=m.score(self.q,[self.c(1,10,20)],self.idx);self.assertEqual((y['precision_at_5'],y['recall_at_5'],y['historical_complete_at_5']),(0.2,0.5,False))
 def test_line_overlap_and_occurrence_are_required(self):
  x=m.score(self.q,[self.c(3,30,40)],self.idx);self.assertEqual((x['precision_at_5'],x['recall_at_5'],x['reciprocal_rank']),(0,0,0))
 def test_wrong_metadata_and_duplicates_rejected(self):
  c=self.c(1,10,20)
  with self.assertRaises(ValueError):m.score(self.q,[c,c],self.idx)
  c['commit_sha']='wrong'
  with self.assertRaises(ValueError):m.score(self.q,[c],self.idx)
 def test_alternative_spans_are_one_unit(self):
  q={'id':'q','kind':'snapshot','units':[{'id':'answer','spans':[{'path':'a.h','start_line':15,'end_line':16,'commit':'old'},{'path':'a.h','start_line':31,'end_line':32,'commit':'old'}]}]}
  x=m.score(q,[self.c(1,10,20),self.c(3,30,40)],self.idx);self.assertEqual((x['precision_at_5'],x['recall_at_5']),(0.4,1.0))
if __name__=='__main__':unittest.main()
