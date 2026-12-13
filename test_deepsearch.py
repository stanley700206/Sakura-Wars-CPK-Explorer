import unittest
from unittest.mock import patch
from deepsearch import inspect,scan_rows
class DeepTest(unittest.TestCase):
 def test_names(self):
    with patch('deepsearch.unpack',return_value=[('root',b'\0MAIN_controller\0ref_foo\0unrelated\0')]):
        hits=list(inspect(b'', ['controller']))
    self.assertEqual([h[2] for h in hits],['MAIN_controller','ref_foo']);self.assertEqual(hits[0][1],1)
 def test_skip(self):
    rows=[dict(archive='x.cpk',name='a.pac',size=1,raw=2)]
    self.assertEqual(list(scan_rows(rows,['x'],lambda:False,lambda *a:None))[0][0],'error')
