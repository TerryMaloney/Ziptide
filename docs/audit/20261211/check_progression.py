"""Read-only audit of Unity text-serialized pilot assets. Exit 1 for broken links,
2 for incomplete pilot checkpoint rollout, 0 for structural success. No runtime claims."""
from pathlib import Path
import re, sys, json
root=Path(sys.argv[1])
content=root/'Ziptide/Assets/Ziptide/Content'
def read(f): return f.read_text(encoding='utf-8-sig') if f.is_file() else ''
def field(t,k):
    m=re.search(r'^ *'+k+r':[ \t]*(.*)$',t,re.M)
    return m[1].strip() if m else ''
def items(t,k):
    m=re.search(r'^  '+k+r':[ \t]*\n((?:  - [^\n]*\n?)+)',t,re.M)
    return [s[4:].strip() for s in m[1].splitlines()] if m else []
def links(t,k):
    return [fieldref[1] if (fieldref:=re.search(r'guid: ([a-f0-9]{32})',s)) else '?' for s in items(t,k)]
assets={}
errors=[]
for meta in (content/'Jobs').rglob('*.asset.meta'):
    g=field(read(meta),'guid')
    if g in assets: errors.append('duplicate job/step GUID '+g)
    assets[g]=meta.with_suffix('')
gaps=[]
for scene,job,n,flag in [('W000_DriftIn','w000_onboard',3,'TUTORIAL_COMPLETE'),('ToxicCity','toxiccity_contract',6,'toxiccity_complete'),('W002_DryCistern','w002_pumps',6,'W002_COMPLETE')]:
    pack=read(content/'Worlds/Packs'/(scene+'_WorldPack.asset'))
    def require(ok,reason):
        if not ok: errors.append(scene+': '+reason)
    require(field(pack,'sceneName')==scene,'missing or wrong pack')
    refs=links(pack,'jobs')
    jobs=[read(assets[g]) for g in refs if g in assets]
    hits=[j for j in jobs if field(j,'jobId')==job]
    require(len(jobs)==len(refs) and len(hits)==1,'missing, ambiguous or unresolved job')
    if len(hits)!=1: continue
    j=hits[0]
    steps=links(j,'steps')
    ids=[field(read(assets[g]),'stepId') if g in assets else '' for g in steps]
    require(len(steps)==n and len(set(steps))==n and all(g in assets and read(assets[g]) for g in steps),'step count, duplicate or broken reference')
    require(field(j,'completionFlag')==flag,'job completion flag')
    if scene=='ToxicCity': require('W001_COMPLETE' in items(pack,'flagsGranted'),'missing ship payoff flag')
    if scene=='W002_DryCistern': require('toxiccity_complete' in items(pack,'flagsRequired'),'missing city prerequisite')
    rev=field(j,'checkpointRevision') or '0'
    if rev.isdigit() and int(rev)>0:
        require(all(ids) and len(set(ids))==n,'unstable step IDs')
        require(field(j,'replayPolicy') not in ('','0'),'unspecified replay policy')
    elif scene=='W000_DriftIn': errors.append('W000 checkpoint not generated')
    else: gaps.append(scene+' legacy mission state')
    print(scene,job,'steps',len(steps),'revision',rev,'stable IDs',sum(bool(i) for i in ids),'requires',items(pack,'flagsRequired'),'grants',items(pack,'flagsGranted'))
beats=json.loads(read(root/'docs/first_hour/first_hour_beats.json'))['beats']
print('Required beats:',sum(b['required'] for b in beats))
for b in beats:
    if b['required']: print(b['id'],b['completionSignal']['id'])
print('BROKEN',errors,'ROLLOUT GAPS',gaps)
sys.exit(1 if errors else 2 if gaps else 0)
