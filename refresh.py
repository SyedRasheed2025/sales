import datetime as dt,json,re,sys,urllib.request as req,urllib.parse as up,xml.etree.ElementTree as et,email.utils as eu
from pathlib import Path
db=Path('public/data.json')
data=json.loads(db.read_text(encoding='utf-8-sig'))
today=dt.datetime.now(dt.timezone.utc).date()
def tags(t):
    return [k for k,v in {
    'Studies':r'power|electrical|substation|transmission|hvdc|grid|solar|wind farm|bess|desalination|data cent|refinery|etap|pscad|battery storage|kv\b|محطة|كهرباء|طاقة',
    'MEP':r'mep|construction|residential|housing|hotel|tower|hospital|stadium|electrical|إسكان|إنشاء',
    'PLC':r'plc|automation|scada|industrial|plant|factory|مصنع',
    'Lighting':r'lighting|residential|housing|hotel|stadium|إنارة',
    'Maintenance':r'maintenance|operation and maintenance|retrofit|صيانة'}.items() if re.search(v,t,re.I)]
def update():
    last=dt.date.fromisoformat(data.get('last','2000-01-01'))
    if (today-last).days<3 and '--force' not in sys.argv:return
    urls=['https://www.saudigulfprojects.com/feed/']
    for q in ['Saudi (substation OR HVDC OR grid OR BESS OR power) (contract OR tender OR bids)','Saudi (construction OR MEP OR housing OR lighting OR industrial OR automation OR maintenance) (awarded OR tender OR bids)','Saudi (project OR contract) (site:aramco.com OR site:acwapower.com OR site:hitachienergy.com OR site:siemens-energy.com OR site:swpc.sa OR site:pif.gov.sa)','السعودية (ترسية OR منافسة OR عقد) (كهرباء OR طاقة OR إنشاء OR صيانة)']:
        urls.append('https://news.google.com/rss/search?'+up.urlencode(dict(q=q+' when:10d',hl='en' if q.isascii() else 'ar',gl='SA',ceid='SA:en' if q.isascii() else 'SA:ar')))
    rows=data['rows']
    def key(t):return re.sub(r'\W','',t.split(' - ')[0].lower())
    seen={key(r[2]) for r in rows}|{r[7] for r in rows}
    ok=0
    for u in urls:
        try:
            with req.urlopen(req.Request(u,headers={'User-Agent':'JABCO-ProjectRadar/1.0'}),timeout=25) as response:
                items=et.fromstring(response.read(5000000)).findall('.//item')
            if not items:continue
            ok+=1
            for i in items:
                t=i.findtext('title') or ''
                link=i.findtext('link') or ''
                if key(t) in seen or link in seen or not re.match(r'https://[^\s"<>]+$',link):continue
                if not re.search('saudi|riyadh|jeddah|jubail|dammam|neom|ksa|المملكة|السعود|الرياض|جدة',t,re.I):continue
                try:d=eu.parsedate_to_datetime(i.findtext('pubDate')).date()
                except Exception:continue
                if not 0<=(today-d).days<=10:continue
                services=tags(t)
                if not services:continue
                stage='Possible award' if re.search('awarded|wins|secures|signed|ترسية',t,re.I) else 'Possible tender' if re.search('invites bids|tender|rfp|منافسة',t,re.I) else 'Announcement'
                study='Studies' in services
                rows.append([str(d),'To verify',t,' · '.join(services),stage+' · Automated headline. Confirm Saudi location, scope, award and dates in the source.', 'Check ETAP / PSCAD scope and model requirements.' if study else 'Check the electrical subcontract scope and vendor requirements.', 'Suggested role only · '+('EPC electrical engineering manager' if study else 'MEP procurement manager')+'. Contact not verified.',link,'',90 if study else 50])
                seen.update([key(t),link])
        except Exception as e:print(u,e)
    if not ok:raise RuntimeError('No feeds returned items')
    data['rows']=[r for r in rows if r[1]!='To verify' or (today-dt.date.fromisoformat(r[0])).days<=90]
    data['scan']=f'Last scan {today} · {ok}/{len(urls)} feeds returned items · Curated review 13 Dec 2026'
    if ok>=3:data['last']=str(today)
if __name__=='__main__':
    if '--build' not in sys.argv:update()
    db.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    Path('public/index.html').write_text(Path('template.html').read_text(encoding='utf-8-sig').replace('/*DATA*/',json.dumps(data).replace('<',r'\u003c')),encoding='utf8')