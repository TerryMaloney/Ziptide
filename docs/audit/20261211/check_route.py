"""Read generated artifacts. No Unity calls. Exit 1 for incomplete evidence."""
import pathlib,sys,re
r=pathlib.Path(sys.argv[1])
z=r/'Ziptide/Assets/Ziptide'
def read(p):return p.read_text(encoding='utf-8-sig',errors='replace') if p.exists() else ''
b=read(r/'Ziptide/ProjectSettings/EditorBuildSettings.asset')
paths=re.findall(r'- enabled: 1\s+path: ([^\r\n]+)',b)
checks={'boot first':bool(paths) and paths[0].endswith('/_Boot.unity')}
for n in ['SpaceLane_Trial','W000_DriftIn','ToxicCity','W002_DryCistern']:
    matches=[p for p in paths if p.endswith('/'+n+'.unity')]
    checks[n+' enabled once and on disk']=len(matches)==1 and (r/'Ziptide'/matches[0]).exists()
checks['outbound']='targetScene: SpaceLane_Trial' in read(z/'Scenes/Generated/W000_DriftIn.unity')
checks['rings']='m_Name: __RING_CITY' in read(z/'Scenes/ToxicCity.unity')
checks['job rev1']=bool(re.search(r'checkpointRevision: 1\s*$',read(z/'Content/Jobs/Generated/W000_DriftIn_Job.asset'),re.M))
checks['manifest identity']='placementId: guild_manifest_primary' in read(z/'Content/Worlds/Packs/W000_DriftIn_WorldPack.asset')
for k,v in checks.items():print('FOUND' if v else 'CHECK',k)
print('FullDevelopment file evidence only; not proof of runtime bindings or performance.')
sys.exit(int(not all(checks.values())))
