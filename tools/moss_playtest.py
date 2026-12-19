"""Summarize one Ziptide logcat capture. Missing evidence is not proof of failure."""
import argparse
import re
from pathlib import Path
from collections import Counter

# Evidence in order, inside one player process. A resumed save is a partial trace.
ROUTE = (
    ("ship", "TRAVEL_OK dest=W000_DriftIn"),
    ("space", "TRAVEL_OK dest=SpaceLane_Trial"),
    ("Moss", "TRAVEL_OK dest=ToxicCity"),
    ("Moss reward", "JOB_REWARD_GRANTED job=toxiccity_contract"),
    ("Cinder", "TRAVEL_OK dest=W002_DryCistern"),
    ("Cinder reward", "JOB_REWARD_GRANTED job=w002_pumps"),
    ("return", "TRAVEL_OK dest=W000_DriftIn"),
)

def report(log):
    counts=Counter()
    prior='startup'
    health={}
    interrupted=False
    process=None
    route=[]
    traces=[]
    reached=0
    events=[]
    for raw in log:
        if 'FATAL EXCEPTION' in raw or 'Fatal signal' in raw:
            counts['fatal markers']+=1
        if 'ZIPTIDE: ' not in raw:
            continue
        line=raw.split('ZIPTIDE: ',1)[1].strip()
        if not line: continue
        event=line.split()[0]
        pid=raw[:raw.index('ZIPTIDE: ')].split()
        if len(pid)>=3 and pid[2].isdigit() and process!=pid[2]:
            if process is not None:
                traces.append((process,reached))
            reached=0
            process=pid[2]
            interrupted=False
            prior='startup'
        if reached<len(ROUTE) and (line+" ").startswith(ROUTE[reached][1]+" "):
            reached+=1
        counts[event]+=1
        if event=='LIFECYCLE':
            interrupted=True
            events.append(raw[:18]+' '+line)
        if event=='HEALTH' and interrupted:
            events.append(raw[:18]+' AFTER_LIFECYCLE '+prior+' '+line)
            counts['after lifecycle']+=1
            interrupted=False
            continue
        if event=='HEALTH':
            fields=dict(re.findall(r'(fps|low1)=([0-9]+(?:[.,][0-9]+)?)',line))
            if 'fps' in fields and 'low1' in fields:
                sample=tuple(float(fields[k].replace(',','.')) for k in ('fps','low1'))
                size=re.search(r'dropped=\d+/(\d+)',line)
                if size and int(size[1])<72:
                    counts['short samples']+=1
                    events.append(raw[:18]+' SHORT_WINDOW '+prior+' '+line)
                    continue
                health.setdefault(prior,[]).append(sample)
        if event=='TRAVEL_OK' and line.partition('dest=')[2].strip():
            prior=line.partition('dest=')[2].split()[0]
            route.append(prior)
        if event=='ZIPLINE_RIDE_END' and 'reason=arrived' in line:
            counts['arrived']+=1
        if event=='QUEST_HEIGHT_FIXED':
            reason=line.split('reason=')[-1].split()[0]
            counts['height:'+reason]+=1
        if event=='FLIGHT_TRACE' and 'analog=' in line:
            counts['analog samples']+=1
        if event in {'HEALTH','HEALTH_SLOW','TRAVEL_OK','TRAVEL_FAIL','JOB_MARKER_MISSING','MOSS_GUIDE','MOSS_FLEET','MOSS_SERVICE_RESTORED',
                     'CINDER_GUIDE','CINDER_VALVE_RETURN','MACHINE_STAGE','COLLECTED',
                     'SOCKET_BUILD','SOCKET_BLOCKED','MINE_COLLECT','KEY_SEATED','ZIPTIDE_ARMED',
                     'SALVAGE_FIND','SALVAGE_FIND_ALREADY_TAKEN','SALVAGE_FIND_FAILED','ARTIFACT_CRADLE','ZIPTIDE_GATE','GATE_FAIL',
                     'MISSION_RESTORED','MISSION_CHECKPOINT_SAVED','MISSION_RESTORE_BLOCKED','MISSION_COMMIT_FAIL',
                     'MISSION_PROFILE_REPLACED','MISSION_MACHINE_RESTORE_FAIL','ARTIFACT_JOIN_HINT','ARTIFACT_JOIN_NO_KEY','ARTIFACT_JOINED','FLIGHT_LAUNCH','FLIGHT_BLOCKED','WORLD_LOCKED',
                     'FLIGHT_RING','FLIGHT_MODE','VEHICLE_MOUNT','VEHICLE_DISMOUNT',
                     'ZIPLINE_RIDE_END','MACHINE_REPAIRED','GARDEN_PLANT','GARDEN_TEND',
                     'GARDEN_TEND_BLOCKED','GARDEN_HARVEST','GARDEN_HARVEST_BLOCKED',
                     'MODULE_TURN','MODULE_REPAIRED','BELT_PLACE','BELT_PICKUP','JOB_REWARD_GRANTED',
                     'FIRST_HOUR_BEAT','CONTRACT_TOAST','WORLD_FLAGS_GRANTED','ORBIT_BAKED'}:
            events.append(raw[:18]+' '+line)
    print('Route:', ' > '.join(route) or 'unobserved')
    for name in ('QUEST_HEIGHT_FIXED','fatal markers','analog samples','FLIGHT_RING',
                 'ZIPLINE_RIDE_START','arrived','MOSS_GUIDE','MOSS_FLEET','MOSS_SERVICE_RESTORED',
                     'CINDER_GUIDE','CINDER_VALVE_RETURN','MACHINE_STAGE','COLLECTED',
                     'SOCKET_BUILD','SOCKET_BLOCKED','MINE_COLLECT','KEY_SEATED','ZIPTIDE_ARMED',
                     'SALVAGE_FIND','SALVAGE_FIND_ALREADY_TAKEN','SALVAGE_FIND_FAILED','ARTIFACT_CRADLE','ZIPTIDE_GATE','GATE_FAIL',
                     'MISSION_RESTORED','MISSION_CHECKPOINT_SAVED','MISSION_RESTORE_BLOCKED','MISSION_COMMIT_FAIL',
                     'MISSION_PROFILE_REPLACED','MISSION_MACHINE_RESTORE_FAIL','ARTIFACT_JOIN_HINT','ARTIFACT_JOIN_NO_KEY','ARTIFACT_JOINED','FLIGHT_LAUNCH','FLIGHT_BLOCKED','WORLD_LOCKED','JOB_REWARD_GRANTED',
                 'GARDEN_PLANT','GARDEN_POUR','GARDEN_TEND','GARDEN_HARVEST',
                 'BELT_PLACE','MODULE_TURN','MODULE_REPAIRED','BELT_SUNK'):
        print(f'{name}: {counts[name]}')
    for name in counts:
        if name.startswith('height:'): print(name,counts[name])
    if counts['GARDEN_PLANT'] and not counts['GARDEN_TEND']:
        print('Review watering: plant logged without a successful tend.')
    for issue in ('MISSION_RESTORE_BLOCKED','MISSION_COMMIT_FAIL','MISSION_MACHINE_RESTORE_FAIL','GATE_FAIL'):
        if counts[issue]:
            print('Review',issue,'in chronology; route markers alone do not prove a clean run.')
    if 'ToxicCity' in route and not counts['JOB_REWARD_GRANTED']:
        print('No new job reward event. Check mission receipt and checkpoint before inferring failure.')
    if counts['ZIPLINE_RIDE_START']>counts['arrived']:
        print('Review releases or interrupted rides.')
    print('First samples after focus changes (see AFTER_LIFECYCLE):',counts['after lifecycle'])
    print('Short windows (<72 frames, see SHORT_WINDOW):', counts['short samples'])
    print('Unity samples by last travel event (windows may span transitions):')
    for scene,samples in health.items():
        avg,low=zip(*samples)
        print(f'{scene}: {len(samples)} windows, average FPS range {min(avg):.1f}-{max(avg):.1f}, lowest reported low1 {min(low):.1f}')
    if not health: print('No sustained HEALTH samples.')
    for ident,n in traces+[(process,reached)]:
        print('Campaign markers, PID',ident, str(n)+'/'+str(len(ROUTE)),
              'next unobserved: '+ROUTE[n][0] if n<len(ROUTE) else 'ordered markers observed; inspect intervening trips')
    if counts['FLIGHT_BLOCKED'] or counts['WORLD_LOCKED']:
        print('Review launch: inspect key seat and story prerequisites separately.')
    if counts['SALVAGE_FIND'] and not counts['ARTIFACT_JOINED']:
        print('Recovery check: first find logged without a join in this capture. Check the holster and second half; not proof of loss.')
    if counts['ARTIFACT_JOINED'] and not counts['KEY_SEATED']:
        print('Recovery check: joined key, no seat observed. Check carried key, socket and resume.')
    print('Chronology:')
    print('\n'.join(events))

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('log',type=Path)
    with args.parse_args().log.open(encoding='utf-8',errors='replace') as log:
        report(log)

