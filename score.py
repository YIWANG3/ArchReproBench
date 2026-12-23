"""Portable one-judge pilot. No network. Keep the registry on the organizer side."""
import argparse,csv,hashlib,json,random,re,secrets
from statistics import mean
from protocol import *

PRIVATE=ROOT/"private"/SUITE

def require(ok,message):
    if not ok:raise ValueError(message)

def unique(items):
    d={}
    for k,v in items:
        require(k not in d,"Duplicate JSON key "+k)
        d[k]=v
    return d

def read(p):
    return json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=unique)

def sha(p):
    with p.open('rb') as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def nonempty(s):
    return isinstance(s,str) and bool(s.strip())

def evaluate(vote):
    require(type(vote)==dict and set(vote)=={'scores','evidence','review'},"Invalid vote schema")
    s,e,r=vote['scores'],vote['evidence'],vote['review']
    for d in (s,e):require(type(d)==dict and set(d)==set(RUBRIC),"Expected six dimensions")
    require(type(r)==list and all(nonempty(k) for k in r),"Review must be an array of strings")
    for key in RUBRIC:
        require(type(s[key])==int and 0<=s[key]<=4,"Expected integer 0..4 in "+key)
        require(nonempty(e[key]) and len(e[key].strip())>=10 and re.search(r'(main|target|clay|left|right|ref1|ref2)',e[key]),"Missing image evidence in "+key)
    require('clay' in e['form'] or 'clay' in e['construction'],"Cite clay for geometry")
    require('left' in e['depth'] and 'right' in e['depth'],"Cite both side views for depth")
    return sum(s[k]*spec[0] for k,spec in RUBRIC.items())/4

def registry():
    PRIVATE.mkdir(exist_ok=True,parents=True)
    f=PRIVATE/'trials.csv'
    conf=PRIVATE/'settings.json'
    if not conf.exists():
        conf.write_text(json.dumps(dict(version=VERSION,suite=SUITE,agents={a:"" for a in AGENTS},judge="",judge_settings="",machine_and_tools="",budget_sec=1800),indent=2,ensure_ascii=False)+'\n')
    if not f.exists():
        require(not list((PRIVATE/'records').glob('*.json')),'Missing registry, restore it before continuing')
        plan=[]
        for i in CATALOG:
            for track in TRACKS:
                p=ROOT/'packs'/f'{i}-{track}.zip'
                for a in AGENTS:
                    plan.append(dict(blind_id=secrets.token_hex(6),agent=a,case=i,track=track,pack=p.name,pack_sha256=sha(p),prompt_sha256=sha(ROOT/'judges'/(i+'.md'))))
        random.SystemRandom().shuffle(plan)
        with f.open('x',newline='') as out:
            w=csv.DictWriter(out,fieldnames=list(plan[0]))
            w.writeheader()
            w.writerows(plan)
    with f.open() as fp:rows=list(csv.DictReader(fp))
    expected={(a,i,t) for a in AGENTS for i in CATALOG for t in TRACKS}
    data={r["blind_id"]:r for r in rows}
    require(len(rows)==len(data)==len(expected) and {(r['agent'],r['case'],r['track']) for r in rows}==expected,"Duplicate or missing trial")
    for bid,row in data.items():
        require(re.fullmatch('[0-9a-f]{12}',bid) and row['pack']==row['case']+'-'+row['track']+'.zip','Invalid assignment')
    return data

def config():
    p=PRIVATE/'settings.json'
    c=read(p)
    require(c.get("suite")==SUITE and c['version']==VERSION and c['budget_sec']==1800 and set(c['agents'])==set(AGENTS),"Wrong pilot settings")
    require(all(nonempty(v) for v in [*c['agents'].values(),c['judge'],c['judge_settings'],c['machine_and_tools']]),"Set exact model versions, judge settings, and hardware in the selected suite’s private settings.json before recording")
    return sha(p)

def verify_pack(row):
    require(sha(ROOT/'packs'/row['pack'])==row['pack_sha256'],'Pack changed, use the frozen revision')
    require(sha(ROOT/'judges'/(row['case']+'.md'))==row['prompt_sha256'],'Judge prompt changed')

def verify_packet(path,row):
    names={'JUDGE.md',*PHOTOS,*(v+'.png' for v in VIEWS)}
    require({p.name for p in path.iterdir() if not p.name.startswith('.')}==names,"Expected 7 pictures and JUDGE.md only")
    require(sha(path/'JUDGE.md')==row['prompt_sha256'],'Wrong judge prompt')
    case=CATALOG[row['case']]
    for p in case['photos']:require(sha(path/p['file'])==p['sha256'],'Wrong reference')
    for name in VIEWS:
        with (path/(name+'.png')).open('rb') as fp:data=fp.read(24)
        require(data[:8]==b'\x89PNG\r\n\x1a\n' and tuple(int.from_bytes(data[n:n+4],'big') for n in (16,20))==resolution(case),'Wrong image type or dimensions')
    return {k:sha(path/k) for k in sorted(names)}

def validate(rec,row,cfg):
    require(rec["trial"]==row and rec['config']==cfg,"Assignment or settings changed")
    require(type(rec['elapsed'])==int and 0<=rec['elapsed']<=1800 and nonempty(rec['usage']),"Missing run log or exceeded time budget")
    if rec['status']=='invalid':
        require(nonempty(rec['reason']) and 'vote' not in rec,'Supply confirmed failure reason')
        return 0.
    require(rec['status']=='judged' and rec['scene'] and len(rec['packet'])==8,'Incomplete record')
    vote=rec['vote']
    points=evaluate(vote)
    require(not vote['review'] or nonempty(rec.get('resolution')),"Review flag needs an independent resolution")
    return points

def record(args,plan):
    row=plan[args.blind_id]
    verify_pack(row)
    cfg=config()
    dest=PRIVATE/'records'/(args.blind_id+'.json')
    require(not dest.exists(),"Already recorded")
    rec=dict(trial=row,config=cfg,elapsed=args.elapsed,usage=args.usage)
    if args.command=='invalid':
        rec.update(status="invalid",reason=args.reason)
    else:
        path=ROOT/'blind'/args.blind_id
        rec.update(status="judged",vote=read(args.vote),resolution=args.resolution,scene=sha(args.scene),packet=verify_packet(path,row))
    points=validate(rec,row,cfg)
    dest.parent.mkdir(exist_ok=True)
    with dest.open("x",encoding='utf-8') as f:json.dump(rec,f,indent=2,ensure_ascii=False)
    print(args.blind_id,points)

def aggregate(plan,values):
    require(set(values)<=set(plan),"Unknown blind ID")
    scores={(r['agent'],r['case'],r['track']):values[bid] for bid,r in plan.items() if bid in values}
    table=[]
    for agent in AGENTS:
        row={"agent":agent}
        for t in TRACKS:
            arr=[scores[agent,i,t] for i in CATALOG if (agent,i,t) in scores]
            row[t+'_n']=len(arr)
            row[t]=round(mean(arr),3) if len(arr)==len(CATALOG) else None
        pairs=[scores[agent,i,"white"]-scores[agent,i,"scratch"] for i in CATALOG if all((agent,i,t) in scores for t in TRACKS)]
        row["paired_n"]=len(pairs)
        row["delta"]=round(mean(pairs),3) if len(pairs)==len(CATALOG) else None
        table.append(row)
    return table

def report(plan):
    values={}
    failed=set()
    records=list((PRIVATE/'records').glob('*.json'))
    cfg=config() if records else None
    for path in records:
        bid=path.stem
        require(bid in plan,'Unknown submission '+bid)
        rec=read(path)
        verify_pack(plan[bid])
        values[bid]=validate(rec,plan[bid],cfg)
        if rec["status"]=='invalid':failed.add(bid)
    table=aggregate(plan,values)
    for row in table:
        for tr in TRACKS:
            row[tr+'_failed']=sum(plan[k]['agent']==row['agent'] and plan[k]['track']==tr for k in failed)
    with (ROOT/('summary-'+SUITE+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(table[0]))
        w.writeheader();w.writerows(table)
    with (PRIVATE/'detail.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['blind_id','agent','case','track','state','score'])
        for k,r in plan.items():
            w.writerow([k,r["agent"],r["case"],r["track"],"invalid" if k in failed else "judged" if k in values else "pending",values.get(k,"")])
    print(f'{SUITE}: {len(values)}/{len(plan)} recorded, {len(failed)} confirmed failures. No track score before completion.')
    for row in table:print(row)
    return table

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    sub=ap.add_subparsers(dest="command",required=True)
    sub.add_parser('report')
    chk=sub.add_parser('check')
    chk.add_argument('vote',type=Path)
    for action in ("record","invalid"):
        p=sub.add_parser(action)
        p.add_argument('blind_id')
        p.add_argument('--elapsed',type=int,required=True)
        p.add_argument('--usage',required=True,help="Token usage or recorded reason unavailable")
        if action=='record':
            p.add_argument("vote",type=Path)
            p.add_argument("scene",type=Path)
            p.add_argument('--resolution')
        else:p.add_argument('--reason',required=True)
    args=ap.parse_args()
    if args.command=="check":
        vote=read(args.vote)
        print('Schema check only, not recorded:',evaluate(vote),'review:',vote['review'])
    else:
        plan=registry()
        if args.command!='report':record(args,plan)
        report(plan)
