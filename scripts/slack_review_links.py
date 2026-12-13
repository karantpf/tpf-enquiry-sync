"""Construct review links using the format observed in Karan/Jonathan's shared Zoho URLs."""
import argparse,json,re
from urllib.parse import urlencode,urlsplit,parse_qs
BASE='https://crm.zoho.com/crm/org689609262/settings/templates'
def review_url(template_id):
    if not re.fullmatch(r'\d{1,19}',str(template_id)):raise ValueError('Numeric template ID required')
    return BASE+'?'+urlencode({'type':'email','templateId':str(template_id)})
def validate_url(url):
    p=urlsplit(url);q=parse_qs(p.query)
    return (p.scheme=='https' and p.netloc=='crm.zoho.com' and p.path=='/crm/org689609262/settings/templates'
            and set(q)=={'type','templateId'} and q['type']==['email']
            and len(q['templateId'])==1 and bool(re.fullmatch(r'\d{1,19}',q['templateId'][0])))
def main():
    p=argparse.ArgumentParser();p.add_argument('template_id');a=p.parse_args();print(review_url(a.template_id))
if __name__=='__main__':main()
