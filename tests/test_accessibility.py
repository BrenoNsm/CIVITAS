import unittest
from pathlib import Path


def luminance(color):
    values=[int(color[i:i+2],16)/255 for i in (0,2,4)]
    linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
    return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))


class Contrast(unittest.TestCase):
    def test_pairs(self):
        css=Path('web/src/style.css').read_text().lower()
        for fg,bg,minimum in [('173a52','ffffff',4.5),('0f766e','ffffff',4.5),
                              ('506479','f5f7fa',4.5),('1e293b','ffffff',4.5),
                              ('def0f4','173a52',4.5),('798c9b','ffffff',3),
                              ('084fa6','ffffff',3),('096961','f0faf8',4.5),
                              ('9a3412','fff7ed',4.5),('173a52','69dfc8',4.5)]:
            self.assertIn(fg,css)
            low,high=sorted(map(luminance,(fg,bg)))
            self.assertGreaterEqual((high+.05)/(low+.05),minimum)
