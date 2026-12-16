import pymupdf as pdf, json
from PIL import Image
from pathlib import Path
out=Path('public/pages')
out.mkdir(parents=True,exist_ok=True)
sheet=Image.new('RGB',(1088,7*306))
data={}
for i,p in enumerate(pdf.open('source/presentation.pdf')):
    data[i+1]=dict(size=list(p.rect),words=p.get_text('words'),images=p.get_image_info())
    pix=p.get_pixmap(matrix=pdf.Matrix(1.5,1.5))
    pix.save(str(out/f'{i+1}.png'))
    sheet.paste(Image.frombytes('RGB',(pix.width,pix.height),pix.samples).resize((544,306)),(544*(i%2),306*(i//2)))
sheet.save('pages.jpg',quality=94)
Path('coordinates.json').write_text(json.dumps(data,default=str,ensure_ascii=False,indent=1))
