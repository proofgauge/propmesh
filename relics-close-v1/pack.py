from build import *
from PIL import Image
import zipfile
arc=ROOT/'preview/relics.zip'
with zipfile.ZipFile(arc,'w',zipfile.ZIP_DEFLATED) as z:
    for name in ['README.md','直し方.md','資料.md','blind.html','views.csv','contacts.csv','text.csv','motion.csv']:
        z.write(ROOT/name,name)
    for k in names:
        for i in range(3):
            file=ROOT/'work/views'/(k+str(i)+'.jpg')
            with Image.open(file) as im:
                assert im.size==(1140,950)
                im.verify()
            z.write(file,'views/'+file.name)
        z.write(ROOT/(k+'.part.json'),k+'.part.json')
    for k in ['arc-chalice','arc-sherd','arc-solidus','arc-denarius','kindle']:
        file=ROOT/'work/movies'/(k+'.mp4')
        assert file.stat().st_size>30000
        z.write(file,'movies/'+file.name)
with zipfile.ZipFile(arc) as z:assert z.testzip() is None
assert arc.stat().st_size<=25000000
print(arc.stat().st_size)
