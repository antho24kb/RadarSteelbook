"""Veille des steelbooks en précommande sur Amazon.fr (source : 4k-ultra-hd.fr, mise à jour par le site le jour même).
python3 veille.py scan            -> affiche les nouveautés à traiter (JSON) ; [] = rien à faire
python3 veille.py marque ID MOT   -> change le statut (video_prete, publie, ignore...)
python3 veille.py liste           -> alertes non terminées
Codes de sortie : 0 ok, 2 source illisible (ne rien conclure, prévenir Antho si cela dure)."""
import re,html,json,subprocess,sys,os,datetime
ICI=os.path.dirname(os.path.abspath(__file__)); ETAT=os.environ.get("ETAT") or ICI+"/etat.json"; TAG="antho24kb-21"
BASE='https://4k-ultra-hd.fr/prochaines-sorties-blu-ray-4k-ultra-hd'
def lire(u):
    r=subprocess.run(['curl','-sL','-m','40','--retry','2','-A','Mozilla/5.0','-w','\n%{http_code}',u],capture_output=True,text=True).stdout
    corps,_,code=r.rpartition('\n'); return corps if code=='200' else ''
def net(x): return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',x))).strip()
def page(h):
    out=[]
    for b in re.split(r'(?=<div class="product-small col )',h)[1:]:
        m=re.search(r'post-(\d+)',b); u=re.search(r'product-title[^>]*><a href="(https://4k-ultra-hd\.fr/film/[a-z0-9-]+)"[^>]*>(.*?)</a>',b)
        if not(m and u): continue
        ic=re.search(r'/r-([A-Z]{4})\.png',b); ex=re.search(r'box-excerpt[^>]*>(.*?)</p>',b,re.S)
        # icône des marchands : 1re lettre Fnac, 2e lettre Amazon (O = en vente)
        out.append(dict(id=m[1],titre=net(u[2]),infos=net(ex[1]) if ex else '',amazon=bool(ic and ic[1][1]=='O'),page=u[1]))
    return out
def tout():
    P={}
    for n in range(1,9):
        r=page(lire(BASE+(f'/page/{n}' if n>1 else '')))
        if n==1 and len(r)<20: print('SOURCE ILLISIBLE : page vide ou mise en page changée',file=sys.stderr); sys.exit(2)
        if not r: break
        for x in r: P[x['id']]=x
    if not any(x['amazon'] for x in P.values()): print('SOURCE ILLISIBLE : aucun logo Amazon trouvé',file=sys.stderr); sys.exit(2)
    return P
def asin(u):
    a=list(dict.fromkeys(re.findall(r'amazon\.fr/(?:[^"\s]*/)?dp/([A-Z0-9]{10})',lire(u)))); return a[0] if len(a)==1 else None
def sauve(E): 
    json.dump(E,open(ETAT+'.tmp','w'),ensure_ascii=False,indent=1); os.replace(ETAT+'.tmp',ETAT)
def scan():
    P=tout(); E=json.load(open(ETAT)) if os.path.exists(ETAT) else None; premier=E is None; E=E or {}; h=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='minutes')
    for i,x in P.items():
        if 'steelbook' not in (x['titre']+x['infos']).lower(): continue
        a=E.get(i)
        if a is None:
            a=E[i]=dict(x,statut='deja_la' if premier and x['amazon'] else 'attend_amazon',vu=h)
        if x['amazon'] and a['statut']=='attend_amazon': a.update(statut='nouveau',type='nouvelle précommande',detecte=h)
        elif x['amazon'] and not a['amazon'] and a['statut']!='nouveau': a.update(statut='nouveau',type='retour en stock',detecte=h)
        a.update(x)
        if a['statut']=='nouveau' and not a.get('asin'):
            a['asin']=asin(x['page'])
            if a['asin']: a['lien']=f"https://www.amazon.fr/dp/{a['asin']}?tag={TAG}"; a['jaquette']=f"https://m.media-amazon.com/images/P/{a['asin']}.01._SCRM_SL1500_.jpg"
    sauve(E); return E
if __name__=='__main__':
    c=sys.argv[1] if len(sys.argv)>1 else 'scan'
    if c=='scan': print(json.dumps([x for x in scan().values() if x['statut']=='nouveau'],ensure_ascii=False,indent=1))
    else:
        E=json.load(open(ETAT))
        if c=='marque': E[sys.argv[2]]['statut']=sys.argv[3]; sauve(E); print(E[sys.argv[2]]['titre'],'->',sys.argv[3])
        else: print(json.dumps([x for x in E.values() if x['statut'] not in('deja_la','attend_amazon','publie','ignore')],ensure_ascii=False,indent=1))
