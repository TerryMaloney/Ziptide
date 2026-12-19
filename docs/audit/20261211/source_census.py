"""Read-only Ziptide source census. Writes only into --out; does not run Unity.
Lexical references are navigation evidence, not proof of execution or absence.
Usage: python source_census.py --repo C:\\Ziptide --out C:\\Ziptide\\docs\\audit\\20261211
"""
import argparse, collections, csv, hashlib, json, pathlib, re, subprocess
from datetime import datetime, timezone
p=argparse.ArgumentParser()
p.add_argument('--repo',required=True);p.add_argument('--out',required=True)
a=p.parse_args();root=pathlib.Path(a.repo).resolve();out=pathlib.Path(a.out).resolve()
out.mkdir(parents=True,exist_ok=True)
def read(p):
    return p.read_text(encoding='utf-8-sig',errors='replace')
def rel(p):
    return p.relative_to(root).as_posix()
def git(*args):
    return subprocess.check_output(['git','--no-optional-locks','-C',str(root),*args],text=True).strip()
def dump(name,data):
    (out/name).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
def table(name,rows,keys):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
assets=root/'Ziptide/Assets';own=assets/'Ziptide'
cs=sorted(own.rglob('*.cs'));texts={rel(f):read(f) for f in cs}
guidmap={}
for f in assets.rglob('*.cs.meta'):
    m=re.search(r'^guid: (\w+)',read(f),re.M)
    if m:guidmap[m.group(1)]=rel(f)[:-5]
scenes=[];serialized=collections.defaultdict(set)
for f in sorted(assets.rglob('*.unity')):
    t=read(f)
    refs=re.findall(r'm_Script: \{fileID: \d+, guid: (\w+)',t)
    for g in refs:serialized[guidmap.get(g,'UNRESOLVED:'+g)].add(rel(f))
    scenes.append(dict(path=rel(f),bytes=f.stat().st_size,
        gameobjects=len(re.findall(r'^--- !u!1 ',t,re.M)),
        renderers=len(re.findall(r'^--- !u!(?:23|137) ',t,re.M)),
        inline_materials=len(re.findall(r'^--- !u!21 ',t,re.M)),
        scripts=len(refs),resolved_script_types=sorted(set(guidmap[g] for g in refs if g in guidmap)),
        unresolved_script_guids=sorted(set(g for g in refs if g not in guidmap)),
        markers=sorted(set(re.findall(r'm_Name: (__\S+)',t)))))
prefabs=list(assets.rglob('*.prefab'))
for f in prefabs:
    for g in re.findall(r'm_Script: \{fileID: \d+, guid: (\w+)',read(f)):
        if g in guidmap:serialized[guidmap[g]].add(rel(f))
asm=[]
for f in sorted(own.rglob('*.asmdef')):
    v=json.loads(read(f));asm.append(dict(path=rel(f),name=v['name'],references=v.get('references',[]),includePlatforms=v.get('includePlatforms',[])))
bootstrap=[];hot=[]
for path,t in texts.items():
    hot.append(dict(path=path,lines=len(t.splitlines()),sha256=hashlib.sha256(t.encode()).hexdigest()))
    for i,line in enumerate(t.splitlines(),1):
        if any(k in line for k in ['[RuntimeInitializeOnLoadMethod','DontDestroyOnLoad(','SceneManager.sceneLoaded +=','SceneManager.LoadScene','BeforeSave +=']):
            bootstrap.append(dict(path=path,line=i,evidence=line.strip()))
symbols=['FirstHourDirector','FirstHourW001Orchestrator','JobDirector','MissionCheckpointSession',
'MissionRewards','JobRewards','SaveSystem','TravelCoordinator','ShipCastOffRuntime','ShipFlightRuntime',
'SpaceTargetRuntime','ReentryArrivalRuntime','RingCityBuilder','ForgeVisualApplier',
'ForgeCreatureVisualApplier','ArtModuleRegistry','RillCompanion','RewardRouter','WiringValidator']
seams=[]
for symbol in symbols:
    definitions=[k for k,v in texts.items() if re.search(r'\b(?:class|struct)\s+'+symbol+r'\b',v)]
    refs=[]
    for path,t in texts.items():
        if path in definitions:continue
        for i,line in enumerate(t.splitlines(),1):
            if re.search(r'\b'+symbol+r'\b',line):
                refs.append(dict(path=path,line=i,text=line.strip()[:240]))
    seams.append(dict(symbol=symbol,definitions=definitions,
        serialized_files=sorted(set(x for k in definitions for x in serialized.get(k,set()))),references=refs))
docs=[]
for f in sorted((root/'docs').rglob('*.md')):
    if out in f.parents:continue
    t=read(f);heads=re.findall(r'^#{1,3} .+',t,re.M)
    docs.append(dict(path=rel(f),lines=len(t.splitlines()),title=heads[0] if heads else '',
        open_boxes=len(re.findall(r'\[ \]',t)),closed_boxes=len(re.findall(r'\[[xX]\]',t))))
build=read(root/'Ziptide/ProjectSettings/EditorBuildSettings.asset')
enabled=re.findall(r'- enabled: 1\s+path: (.+)',build)
counts=collections.Counter(f.relative_to(own).parts[0] for f in cs)
summary=dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),repo=str(root),
    commit=git('rev-parse','HEAD'),branch=git('branch','--show-current'),
    source_status=git('status','--porcelain','--untracked-files=normal'),
    unity_version=read(root/'Ziptide/ProjectSettings/ProjectVersion.txt').strip(),
    packages=json.loads(read(root/'Ziptide/Packages/manifest.json'))['dependencies'],
    cs_by_area=dict(counts),project_cs_files=len(cs),document_count=len(docs),
    enabled_build_scenes=enabled,scene_count=len(scenes),prefab_count=len(prefabs),
    asset_extensions=dict(collections.Counter(f.suffix.lower() for f in assets.rglob('*') if f.is_file() and f.suffix!='.meta')),
    limitations=['Lexical census is not a C# call graph or compiler.',
    'No Unity, Android, runtime or headset validation performed.',
    'Script GUIDs not found in Assets can belong to Packages; not classified as missing scripts.',
    'Scenes counted as serialized on disk; runtime-created content is separate.',
    'Documentation counts do not establish implementation or completion.'])
dump('source_snapshot.json',summary);dump('scene_inventory.json',scenes)
dump('assembly_map.json',asm);dump('integration_evidence.json',seams)
table('document_index.csv',docs,['path','lines','title','open_boxes','closed_boxes'])
table('lifecycle_sites.csv',bootstrap,['path','line','evidence'])
table('source_inventory.csv',sorted(hot,key=lambda x:-x['lines']),['path','lines','sha256'])
print(json.dumps({k:v for k,v in summary.items() if k not in ['packages','source_status','asset_extensions']},indent=2))
print('TOP_SOURCE_FILES',json.dumps(sorted(hot,key=lambda x:-x['lines'])[:12],indent=2))
print('TARGET_SCENES',json.dumps([{k:v for k,v in s.items() if k not in ['resolved_script_types','unresolved_script_guids','markers']} for s in scenes if any(n in s['path'] for n in ['_Boot.unity','ToxicCity.unity','W000_DriftIn.unity','W002_DryCistern.unity','SpaceLane'])],indent=2))
print('LIFECYCLE_SITES',len(bootstrap))
