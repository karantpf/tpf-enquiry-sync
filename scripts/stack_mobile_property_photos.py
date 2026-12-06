"""Apply Karan's mobile full-width photo standard without changing content/links."""
from lxml import html
CSS='''@media only screen and (max-width:620px){
.compare-stack,.compare-stack>tbody,.compare-stack>tbody>tr{display:block!important;width:100%!important;box-sizing:border-box!important}
.compare-stack .compare-image-cell,.compare-stack .compare-copy{display:block!important;width:100%!important;max-width:100%!important;box-sizing:border-box!important}
.compare-stack .compare-image-cell{padding:0!important}
.compare-stack .compare-image{display:block!important;width:100%!important;max-width:100%!important;height:auto!important}
.compare-stack .compare-copy{padding:14px 0 0!important}
.property-card .home-image-frame{height:auto!important}
.property-card .home-photo{display:block!important;width:100%!important;max-width:100%!important;height:auto!important}
}'''
def transform(content):
 tree=html.fromstring(content);cells=tree.xpath('//td[contains(concat(" ",normalize-space(@class)," ")," compare-image-cell ")]');photos=tree.xpath('//img[contains(concat(" ",normalize-space(@class)," ")," home-photo ")]')
 if not cells and not photos:return content,{'changed':False,'reason':'No comparison/card photos; existing hero unchanged'}
 for cell in cells:
  table=cell.getparent()
  while table is not None and table.tag!='table':table=table.getparent()
  if 'compare-stack' not in table.get('class','').split():table.set('class',(table.get('class','')+' compare-stack').strip())
 for image in photos:
  td=image.getparent()
  while td is not None and td.tag!='td':td=td.getparent()
  if td is not None and 'home-image-frame' not in td.get('class','').split():td.set('class',(td.get('class','')+' home-image-frame').strip())
 styles=tree.xpath('//style')
 if styles:style=styles[-1]
 else:style=html.Element('style',type='text/css');tree.insert(0,style)
 if '.compare-stack .compare-copy{padding:14px 0 0!important}' not in (style.text or ''):style.text=(style.text or '')+'\n'+CSS
 return '<!DOCTYPE html>\n'+html.tostring(tree,encoding='unicode',method='html'),{'changed':True,'comparison_photos':len(cells),'generic_photos':len(photos)}
