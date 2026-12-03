"""Archive verbatim reference sections and derive the design contract; no Zoho writes."""
from html.parser import HTMLParser
from pathlib import Path
import hashlib,re,json
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'reference/11-hobson-street-meta-enquiry.html').read_text()
class Rows(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=False);self.depth=0;self.target=None;self.start=None;self.rows=[]
 def pos(self):
  line,col=self.getpos();return sum(len(x) for x in source.splitlines(True)[:line-1])+col
 def handle_starttag(self,tag,attrs):
  if tag=='table':
   self.depth+=1
   if 'email-shell' in dict(attrs).get('class','').split():self.target=self.depth
  if tag=='tr' and self.depth==self.target:self.start=self.pos()
 def handle_endtag(self,tag):
  if tag=='tr' and self.depth==self.target and self.start is not None:
   end=source.index('>',self.pos())+1;self.rows.append(source[self.start:end]);self.start=None
  if tag=='table':
   if self.depth==self.target:self.target=None
   self.depth-=1
p=Rows();p.feed(source);assert len(p.rows)==10,len(p.rows)
names=['header','hero','intro','layouts','features-and-primary-button','quiz','preapproval-reply','comparisons','closing-signature','footer']
out=ROOT/'reference/blocks';out.mkdir(exist_ok=True)
for i,(name,block) in enumerate(zip(names,p.rows),1):(out/f'{i:02}-{name}.html').write_text(block)
style=re.search(r'<style type="text/css">.*?</style>',source,re.S)[0];(out/'responsive-css.html').write_text(style)
intro='''# TPF enquiry email design standard

Authoritative source: reference/11-hobson-street-meta-enquiry.html, Jonathan's supplied reference. This replaces every earlier design, including the 15 Picton style. File SHA-256: SOURCE_HASH. The source is archived verbatim; its Vardon example is NOT authorization to use Vardon in a generated email.

## Fixed design contract

| Element | Exact standard |
|---|---|
| Shell | 600px maximum width, width 100%, table-layout fixed; white #ffffff; outer background #f2f5f9 |
| Font | Arial, Helvetica, sans-serif !important on all text; signature descendants override; no new typeface |
| Navy | #0e2240 header, primary buttons, quiz button and footer |
| Header accent | #afd4ff address / From-price line; white H1/logo |
| Logo | https://cdn.prod.website-files.com/6909bb1c8f634168cba143a6/6a5ed57cf2cc29a7f741b52c_tpf-logo-white.png ; width 140, height auto, bottom margin 16 |
| Header | padding 24px 24px 26px; H1 27/35px, margin 0 0 8px, -0.5px letter spacing; desktop 30/39px; address/price 18/27px bold |
| Hero | linked, width 600, width 100%, max-width 600, height auto; no added outer padding; actual descriptive alt |
| Content gutters | 24px; .pad becomes 36px at min-width 621px |
| H2 | 21/29px, bold, -0.3px; desktop 23/31px |
| Layout cards | 1px #dfe6ef border; radius 8; padding 18px; two 256px cells separated by 16px; stack at max-width 620px with 12px vertical gap; one available layout uses one full-width card |
| Primary buttons | #0e2240 fill/border, radius 8, white 17/22px bold; padding 15px 26px; full width at max-width 400px with 12px horizontal inner padding; native MSO padding retained |
| Quiz | #a9cefc fill, radius 16px; top spacing 26px; inner 26px 22px, desktop cardpad horizontal 28px |
| Grey text | #5a6b87; supporting text #33476f; quiz paragraph #1b3a6b |
| Comparison | each row padding 20px 0; bottom 1px #e3e9f1; photo cell 176px, image radius 7, height auto, cell top 4px; copy left 20px; name #1c5fbf 18/25px bold underlined; suburb 14/21, price 16/24 bold, specs 14/22 |
| Comparison mobile | max 480: image 128px, copy left 16px; max 360: image 104px, copy left 14px |
| Closing | padding 16px 24px 28px; reply prompt then Talk soon, then signature |
| Footer | navy, padding 24px; address/licence 12/20px #c5d4e8; enquiry reason 11/18px; unsubscribe #afd4ff 12/20px, padding-top 12 |

## Required order and content

1. Navy logo/H1/location/From-price header.
2. Full-width linked hero, placement hero-image.
3. Native greeting and existing approved intro, with minimal factual adaptation for current available layouts.
4. Choose your layout cards from currently available live stock; never present a sold layout as a current choice. Use one card if only one available layout remains.
5. Verified one-line feature sentence; published estimated completion if present; primary View Info Pack & Availability button.
6. Calculator · 2-minute quiz; Could this fit your budget?; Find out my budget button.
7. Grey pre-approval reply line.
8. Three active same-city comparison rows: photo, name/arrow, suburb, live price/range, beds/baths/parking; then city browse link. No Vardon. Preserve campaign/source/medium/contact tracking and placement-specific image/text utm_content. Comparison pf_prop follows that comparison property, as in the reference.
9. Tell me what would suit you.; reply prompt; Talk soon,; native signature.
10. Navy address/licence/enquiry-reason/unsubscribe footer.

Remove the old Looking in Christchurch/Hamilton panel and Why people use/stats block. Investor versions use the same structure and retain their existing investor copy. Preserve Zoho subject, name, folder, category and audience split.

## Tokens and data updates

The reference's portable tokens are adapted ONLY in the Zoho payload to the already verified internal forms: ${!Contacts.First_Name}, ${!Contacts.id}, ${!userSignature}, ${!Unsubscribe.Default}. Do not change these to portable tokens in saved Zoho HTML. Never URL-encode the raw contact token; query parameters precede #quiz. Native unsubscribe is unchanged.

Header price and each comparison-row price MUST be independently addressable in the manifest and saved HTML. A sold comparison swaps the complete row as one unit: photo, name, suburb, price, specs, tracking links and alt text, using a verified active replacement in the same city and recording one deduplicated alert. No partial stale row may remain. Preserve existing campaign parameters; separate image/text placement IDs. Missing usable photo/price/layout data is a reported blocker, never guessed. The 17-template rollout and schedule stay gated until Karan approves the Hobson pilot.

## Exact source HTML blocks

The following fenced blocks are literal slices of the attached file, not reconstructed examples. Variable facts, copy, tokens and Vardon content must follow the rules above. Each slice is also saved under reference/blocks/ for deterministic reuse.

'''.replace('SOURCE_HASH',hashlib.sha256(source.encode()).hexdigest())
for name,block in zip(names,p.rows):intro+='### '+name+'\n\n```html\n'+block+'\n```\n\n'
intro+='### Exact responsive CSS\n\n```html\n'+style+'\n```\n'
(ROOT/'STANDARD.md').write_text(intro)
print('Archived 10 literal reference blocks and responsive CSS; wrote STANDARD.md')
