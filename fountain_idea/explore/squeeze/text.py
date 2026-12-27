import sys,re,html
for f in sys.argv[1:]:
    t=open(f,errors='ignore').read(); t=re.sub(r'(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>','',t); t=re.sub(r'(?i)<(br|/p|/div|/li|/tr|/h\d|/pre)[^>]*>','\n',t); t=html.unescape(re.sub(r'<[^>]+>','',t)); t=re.sub(r'[ \t]+',' ',t); t=re.sub(r'\n\s*\n+','\n',t); open(f+'.txt','w').write(t); print(f,len(t))
