"""Compare native image bindings while Zoho rekeys returned CIDs on each GET."""
import hashlib,json
def normalize_inline(text,template):
 for image in template.get('inline_images',[]):
  cid=image.get('cid');name=image.get('file_name');size=image.get('file_size')
  if cid and name and size:text=text.replace(cid,'[[ZOHO_INLINE:'+name+':'+str(size)+']]')
 return text
def body_fingerprint(template):
 return hashlib.sha256(normalize_inline(template.get('mail_content') or template['content'],template).encode()).hexdigest()
def inline_metadata(template):
 return [{k:v for k,v in item.items() if k!='cid'} for item in template.get('inline_images',[])]
def attachment_metadata(template):
 result=[]
 for item in template.get('attachments',[]):
  item=json.loads(json.dumps(item));details=item.get('details',{})
  if details.get('file_name') and details.get('file_size'):details.pop('file_id',None)
  result.append(item)
 return result
