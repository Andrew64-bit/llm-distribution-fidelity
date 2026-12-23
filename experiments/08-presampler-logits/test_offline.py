import unittest
from analyze import classify,softmax,tvd
from verify_archive import verify
class Tests(unittest.TestCase):
 def test_class(self):
    for piece in (b'A',b' A',b'\tA',b'\xc2\xa0A'):self.assertEqual(classify(piece),'A')
    self.assertEqual(classify(b' B'),'B')
    for piece in (b'',b' ',b'AB',b'a',b'\xff'):self.assertEqual(classify(piece),'OTHER')
    self.assertEqual(classify(b'A',True),'OTHER')
 def test_softmax(self):
    p,_=softmax([10000.,10000.]);self.assertEqual(p,[.5,.5])
    self.assertEqual(tvd({'A':.5,'B':.5},{'A':1.,'B':0.}),.5)
 def test_archive(self):self.assertEqual(verify(),12)
if __name__=='__main__':unittest.main()
