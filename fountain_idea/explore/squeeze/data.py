# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Build test.json (sample contacts by source, plain-English lines, pages) and train.txt (ham radio Q&A up to June 2025) from raw/. See get.sh."""
import re,json,html,glob,os
import xml.etree.ElementTree as ET
R='raw/'; rd=lambda f:open(R+f,errors='ignore').read()
def asc(t):
    for a,b in {'\u2019':"'",'\u2018':"'",'\u201c':'"','\u201d':'"','\u2013':'-','\u2014':'-','\u2026':'...','\u00a0':' ','\u00b0':' deg','\u03a9':' ohm','\u00b5':'u','\u03bc':'u'}.items(): t=t.replace(a,b)
    return re.sub(r'[ \t]+',' ',''.join(c for c in t if c=='\n' or 32<=ord(c)<127)).strip()
one=lambda t:re.sub(r'\s+',' ',asc(t)).strip()
Q={}
d=rd('q3.pdf.txt'); a,b=d.split('SSB-QSO')
Q['darc-cw']=[one(p) for p in re.split(r'\n\s*\n',a.split('lang')[1].split('Erkl')[0]) if p.strip()]
b=re.sub(r'\(alternative:.*?Dresden\)|\[.*?\]','',b,flags=re.S)
Q['darc-phone']=[one(p) for p in re.split(r'\n\s*\n',b) if p.strip()][:10]
e=rd('q6.php.txt'); e=e[e.index('CQ CQ CQ, DE G3YWX'):e.index("Note: '=' sign")]; Q['elec-notes']=[one(l) for l in e.split('\n') if l.strip()]
k=rd('q21.pdf.txt'); k=k[k.index('CQ CQ DE N7MQ N7MQ K'):k.index('N7MQ: E E')]; k=re.sub(r'\n\s*\n','\n',k); out=[]
for l in k.split('\n'):
    if re.match(r'\s*(CQ CQ DE|N7MQ DE KK6M|KK6M DE N7MQ|BK )',l) and not (out and re.search(r'(HW\?|HW NW\?|TOWER MONKEY =|AGN SK|THE DREAM =)\s*$',out[-1]) ) and not (out and out[-1].endswith('AR SK N7MQ DE')): out.append(l.strip())
    elif l.strip(): out[-1]+=' '+l.strip()
Q['kk6m']=[one(x) for x in out]
i=rd('q1.html.txt'); i=i[i.index('QRL? QRL? DE EI0HQ'):i.index('\u2014 IARU')].replace('E E\nE','E E'); Q['iaru']=[one(l) for l in i.split('\n') if len(l)>3]
w=re.findall(r'"((?:W8RIT|KW8K|CQ CQ CQ DE W8RIT)[^"]*)"',rd('q4.htm.txt')); Q['w8rit']=[one(x) for x in w if len(x)>15]
l=rd('q33.html.txt'); Q['lids']=[one(x) for x in re.findall(r'^(?:K9XYZ|M0ABC): (.*)$',l,re.M)]
Q['oeradio']=[one(x) for x in ["CQ CQ CQ DE OE0AAA OE0AAA OE0AAA K","OE0AAA DE OE0BBB OE0BBB K","OE0BBB DE OE0AAA = GM OM TNX FER CALL = UR RST 579 579 = QTH KLAGENFURT = NAME FRED = HW CPY? OE0BBB DE OE0AAA KN","OE0BBB DE OE0AAA = TNX FB QSO = 73 ES HPE CUAGN OE0BBB DE OE0AAA SK"]]
p=rd('q23.html.txt'); f=lambda s,e:one(p[p.index(s):p.index(e)])
Q['psk31']=[f('CQ CQ de K8TGR','The Responding'),f('K8TGR de KE8ENU KE8ENU pse','The Calling Station Resp'),f('KE8ENU de K8TGR\nThanks','The Responding Station Responds'),f('K8TGR de KE8ENU\n Hello','The Calling Station (Sends'),f('KE8ENU de K8TGR\n FB','The Responding Station (Sends'),f('K8TGR de KE8ENU\n Tnx','Things to')]
g=re.sub(r'\s+',' ',rd('q7.pdf.txt')); Q['fists']=[one(x) for x in re.findall(r'(WA3XYZ DE KC0OBU GM \(.*?KN|KC0OBU DE WA3XYZ R GM DAN.*?KN|WA3XYZ DE KC0OBU R blah.*?KC0OBU K\b|KC0OBU DE WA3XYZ R FB DAN.*?CL)',g)]; Q['fists']=[re.sub(r'\([A-Z0-9, etc]*\) ?','',re.sub('blah, ','',x)).strip() for x in Q['fists'] if 'Then the other' not in x]
j=rd('q27.pdf.txt'); s=re.findall(r'(?:\u2192|\u2190) (\S+: .*?)\u2662?\s*$',j,re.M); Q['js8']=[one(x) for x in s if '\u2662' not in x][:14]
CUT='2025-06-01'
def clean(h): h=re.sub(r'(?s)<pre>.*?</pre>',' ',h); h=re.sub(r'\$[^$]{1,200}\$',' ',h); return asc(html.unescape(re.sub(r'<[^>]+>','',h)))
thread={}; parent={}; new=[]
for _,r in ET.iterparse('raw/se/Posts.xml'):
    if r.tag!='row': continue
    pid=r.get('ParentId') or r.get('Id'); parent[r.get('Id')]=pid
    if r.get('CreationDate')<CUT: thread.setdefault(pid,[]).append((r.get('CreationDate'),asc(r.get('Title') or '')+'\n'+clean(r.get('Body') or '')))
    r.clear()
for _,r in ET.iterparse('raw/se/Comments.xml'):
    if r.tag!='row': continue
    t=asc(re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',r.get('Text')))
    if r.get('CreationDate')<CUT: thread.setdefault(parent.get(r.get('PostId'),'x'),[]).append((r.get('CreationDate'),t))
    elif 'http' not in t and '`' not in t and '$' not in t: new.append(one(re.sub(r'^@\S+ ?','',t)))
    r.clear()
docs=['\0'.join(x[1].strip() for x in sorted(v)) for v in thread.values()]
pages=[]
for f in sorted(glob.glob('raw/pages/2[56]*.txt')):
    t=asc(open(f,errors='ignore').read()); t=re.sub(r'(?m)^=.*?=\s*$','',t); t=re.sub(r'(?i)=? ?(now|end of) \d+ wpm.*','',t); pages.append(re.sub(r'\n\s*\n+','\n\n',t).strip())
json.dump(dict(qso=Q,chat=[c for c in new if 20<=len(c)<=300],pages=pages),open('test.json','w')); open('train.txt','w').write('\1'.join(docs))
for k,v in Q.items(): print(k,len(v),sum(map(len,v)),'|',v[min(2,len(v)-1)][:110])
print('chat',len(new),len([c for c in new if 20<=len(c)<=300]),new[:2]); print('pages',[len(p) for p in pages]); print(pages[1][:300]); print('train MB',os.path.getsize('train.txt')/1e6,len(docs))
