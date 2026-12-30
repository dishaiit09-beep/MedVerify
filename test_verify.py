import unittest
from types import SimpleNamespace as Obj
from verify import *
class Checks(unittest.TestCase):
    def check(self,text,src=None,fn=lambda *_:(S,.99)):
        return review(text,src or {3:'120 people'},fn)[0]
    def test_missing(self):self.assertEqual(self.check('Trial')['label'],U)
    def test_unknown(self):self.assertEqual(self.check('Trial [1]')['label'],U)
    def test_number(self):self.assertEqual(self.check('100 people [3]')['label'],U)
    def test_decimal(self):self.assertEqual(len(list(units('Rate 2.5%. [3] Next [4].'))),2)
    def test_after(self):self.assertEqual(self.check('120 people. [3]')['refs'],[3])
    def test_low(self):self.assertEqual(self.check('Trial [3]',fn=lambda *_:(S,.55))['label'],U)
    def test_multiple(self):self.assertEqual(self.check('Trial [3, 4]',{3:'a',4:'b'},lambda s,c:(S if s=='a' else C,.95))['label'],U)
    def test_refusal(self):self.assertEqual(review_answer(Obj(status='safety')),[])
    def test_adapter(self):
        x=Obj(status='answered',text='The trial enrolled 120 people [7].',sources=[Obj(number=7,text='The trial enrolled 120 people.')])
        self.assertEqual(review_answer(x)[0]['label'],S)
    def test_long(self):self.assertIsNone(predict('trial '*600,'trial')[1])
if __name__=='__main__':unittest.main()
