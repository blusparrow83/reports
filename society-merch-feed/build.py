import re,html,json,csv,subprocess,xml.etree.ElementTree as ET
SRC='https://www.thesocietyleaders.com/rts/store-catalog/public/feeds/google/products'
def get(u): return subprocess.run(['curl','-sfL','--max-time','30',u],capture_output=True,text=True,check=True).stdout
r=ET.fromstring(get(SRC))
D=[{c.tag.split('}')[-1]:(c.text or '') for c in i} for i in r.iter() if i.tag.split('}')[-1] in('item','entry')]
M=re.compile('the-society-golf|corduroy-hat|rope-cap|camo-hoodie|society-(eagle|vignettes|wheel|retro|snake|liberty|crew|standard|tiger|handcrafted)')
rows=[];shapes={}
dec=json.JSONDecoder()
for d in D:
    slug=d['link'].split('/product/')[-1]
    if not M.search(slug): continue
    h=get(d['link'])
    opts=[]
    i=h.find('"options":[')
    if i>=0:
        try: opts=dec.raw_decode(h[i+10:])[0]
        except Exception as e: raise SystemExit(f'parse fail {slug}: {e}')
    od={o.get('name'):o.get('choices_multi_select') or str(o.get('choices','')).split(',') for o in opts}
    shapes[slug]=od
    vimg={}
    j=h.find('"variations":[')
    for v in (dec.raw_decode(h[j+13:])[0] if j>=0 else []):
        sel=v.get('selected_options_values') or {}
        sel=json.loads(sel) if isinstance(sel,str) else sel
        col=next((a for k,a in sel.items() if 'col' in k.lower()),'')
        ims=v.get('images') or []
        front=next((x['image'] for x in ims if x.get('alt_text')=='front'),ims[0]['image'] if ims else '')
        if front: vimg.setdefault(col,front)
    sizes=next((v for k,v in od.items() if 'size' in k.lower()),[''])
    colors=next((v for k,v in od.items() if 'col' in k.lower()),[''])
    desc=' '.join(re.sub(r'<[^>]+>',' ',html.unescape(d['description'])).split())[:4900]
    hat='hat' in slug or 'cap' in slug
    for c in colors:
        for s in sizes:
            rows.append(dict(id=re.sub(r'[^a-z0-9]+','-',f"{slug[:30]}-{c}-{s}".lower()).strip('-')[:50],item_group_id=d['id'],title=d['title'],description=desc,link=d['link'],image_link=vimg.get(c) or d.get('image_link',''),availability=d['availability'],price=d['price'],condition='new',brand='The Society',identifier_exists='no',google_product_category='Apparel & Accessories > Clothing Accessories > Hats' if hat else 'Apparel & Accessories > Clothing',color=c,size=s or ('One size' if hat else ''),gender='unisex',age_group='adult'))
for k,v in shapes.items(): print(k[:45],{a:len(b) for a,b in v.items()}, [x for a,b in v.items() if 'col' in a.lower() for x in b][:6])
assert rows and all(x['color'] and x['image_link'] for x in rows),'bad rows; not writing the feed'
w=csv.DictWriter(open('society-merch-feed.tsv','w'),fieldnames=rows[0].keys(),delimiter='\t');w.writeheader();w.writerows(rows)
print('products',len(shapes),'rows',len(rows),'no-color rows',sum(not x['color'] for x in rows))
