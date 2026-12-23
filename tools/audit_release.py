"""Audit the exact Git index for the public snapshot. Requires git and zstd."""
import hashlib,json,subprocess,re
from urllib.parse import unquote,urlsplit
from pathlib import Path

root=Path(__file__).resolve().parents[1]

def git(*args):
    return subprocess.check_output(['git',*args],cwd=root)

def need(ok,label):
    if not ok:raise ValueError(label)

index={}
for entry in git('ls-files','-s','-z').split(b'\0'):
    if not entry:continue
    meta,name=entry.decode().split('\t',1)
    mode,oid,stage=meta.split()
    need(mode=='100644' and stage=='0',name)
    index[name]=oid

def read(name):
    return git('cat-file','blob',index[name])

def digest(data):
    return hashlib.sha256(data).hexdigest()

catalog=json.loads(read('catalog.json'))
allowed=set('''.gitattributes .gitignore README.md CASES.md CREDITS.md DESIGN.md RUNBOOK.md pairwise.md
catalog.json cases.tsv release.csv check.cjs gallery.py pack.py protocol.py review.py score.py test_bench.py view.html.in white.py
tools/probe.py tools/audit_release.py tools/verify_starters.py demo/example.json demo/probe.blend demo/probe-03/JUDGE.md'''.split())
allowed.update('demo/probe-03/'+k+'.png' for k in ('main','clay','left','right'))
public={}
blocked=set()
for r in catalog:
    i=r['id']
    allowed.update([f'inputs/{i}/starter.blend',f'previews/{i}.jpg',f'judges/{i}.md',f'tasks/{i}.md'])
    for p in r['photos']:
        if not p['bundled']:
            blocked.add(p['sha256'])
            continue
        page=p['page']
        need(unquote(page).startswith(('https://commons.wikimedia.org/wiki/File:', 'https://www.flickr.com/photos/')),page)
        need(p['author'].strip() and p['terms'] and p['license'] in {
            'CC0','Public domain','Attribution','CC BY 2.0','CC BY 3.0','CC BY 3.0 at','CC BY 4.0',
            'CC BY-SA 1.0','CC BY-SA 2.0','CC BY-SA 3.0','CC BY-SA 4.0'
        },page)
        for url in p['terms']:
            parsed=urlsplit(url)
            need((parsed.scheme in ('http','https') and parsed.hostname=='creativecommons.org'
                  and parsed.path.startswith(('/licenses/by/','/licenses/by-sa/','/publicdomain/zero/')))
                 or (p['license'] in ('Public domain','Attribution') and url==page+'#Licensing'),url)
        name=f"inputs/{i}/"+p['file']
        public[name]=p['sha256']
        allowed.add(name)
        if i=='03':allowed.add('demo/probe-03/'+p['file'])
need(len(public)==len(set(public.values()))==81 and len(blocked)==9,'Reference counts')
need({r['id'] for r in catalog if not all(p['bundled'] for p in r['photos'])}=={'16','17','21'},'Pending rooms')
need(set(index)==allowed,sorted(set(index)^allowed))
need(read('demo/probe-03/JUDGE.md')==read('judges/03.md'),'Wrong demo prompt')
for name in sorted(allowed):
    b=read(name)
    need(digest(b) not in blocked,name)
    if name in public:need(digest(b)==public[name],name)
    if name.startswith('demo/') and name.endswith('.jpg'):need(digest(b)==public['inputs/03/'+Path(name).name],name)
    if name.endswith('.blend'):b=subprocess.check_output(['zstd','-qdc'],input=b)
    if name.endswith(('.jpg','.png','.blend')):need(not re.search(rb'(?i)/(users|home|private/tmp|var/folders|volumes)/',b),name)
    else:
        t=b.decode('utf-8')
        need(not re.search(r'(?i)/(users|home|private/tmp|var/folders|volumes)/[^ \r\n]+',t),name)
        if name.endswith('.md'):
            for href in re.findall(r'\]\(([^)]+)\)',t):
                if href.startswith(('https:','http:','<https:','<http:','#')):continue
                target=(root/name).parent/href.strip('<>').split('#')[0]
                need(target.resolve().relative_to(root).as_posix() in allowed,(name,href))
    need(not re.search(rb'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[a-zA-Z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----',b),name)
print(f'Index verified: {len(allowed)} paths. {len(public)} attributed references, {len(blocked)} omitted, 30 starter scenes. No restricted hashes or local home paths detected.')
