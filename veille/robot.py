"""Lancé par GitHub Actions. Prévient Antho (ticket GitHub) et réveille Claude seulement s'il y a du nouveau.
ESSAI=1 : n'envoie rien, affiche seulement."""
import os,json,subprocess,shutil,urllib.request,sys
import veille
ESSAI=os.environ.get('ESSAI')=='1'
if not os.path.exists(veille.ETAT): shutil.copy(veille.ICI+'/etat-initial.json',veille.ETAT)
E=veille.scan()
N=[(i,a) for i,a in E.items() if a['statut']=='nouveau']
print(f'{len(E)} steelbooks suivis, {len(N)} nouveauté(s)')
for i,a in N:
    titre=f"Alerte préco : {a['titre']}" if a['type']!='retour en stock' else f"De retour en stock : {a['titre']}"
    corps=f"@antho24kb\n\n{a['infos']}\n\nAmazon : {a.get('lien','fiche non trouvée')}\nSource : {a['page']}\nType : {a['type']}"
    print(titre)
    if ESSAI: continue
    subprocess.run(['gh','issue','create','--title',titre,'--body',corps,'--assignee','antho24kb'],check=True)
    url,jeton=os.environ.get('CLAUDE_FIRE_URL'),os.environ.get('CLAUDE_FIRE_TOKEN')
    if url and jeton:
        q=urllib.request.Request(url,data=json.dumps({'text':titre+'\n'+corps}).encode(),headers={'Authorization':'Bearer '+jeton,'anthropic-beta':'experimental-cc-routine-2026-04-01','anthropic-version':'2023-06-01','Content-Type':'application/json'})
        try: urllib.request.urlopen(q,timeout=60)
        except Exception as e: print('::warning::Claude non réveillé :',e)
    a['statut']='signale'; veille.sauve(E)
