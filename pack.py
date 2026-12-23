"""Package and independently read back all paired tasks. Uses only the stdlib."""
import csv,hashlib,zipfile,io
if not __debug__: raise RuntimeError("Do not disable package integrity checks")
from protocol import *

def digest(b):
    return hashlib.sha256(b).hexdigest()

def encoded(s):
    return s.encode("utf-8")

def write(path,data):
    if path.exists() and path.read_bytes()==data:return
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(data)

def archive(files):
    fp=io.BytesIO()
    with zipfile.ZipFile(fp,'w') as z:
        for n,data in files.items():
            inf=zipfile.ZipInfo(n,(2026,1,1,0,0,0))
            inf.create_system=3
            inf.external_attr=0o100644<<16
            z.writestr(inf,data)
    return fp.getvalue()

def build():
    seen=set()
    rows=[]
    credits_all=["# Reference photographs / 实拍来源与许可\n\nPhotos remain under their individual terms. Links identify the creators and source pages. Bundled copies are unchanged source renditions, including resized versions supplied by Wikimedia. The three demo references repeat case 03.\n"]
    cases=["# 30 cases / 建筑目录\n","**●** 表示三张实拍均随库提供。其余题目可查看主机位来源、白模、题目和裁判检查点。白模预览为独立的体量示意。\n","| ID | 建筑与主机位 | 实拍 | 起步体量 | 材料 |","| --- | --- | --- | --- | --- |"]
    for i,r in ALL_CASES.items():
        credits_all.append(credits(r))
        write(ROOT/'judges'/(i+'.md'),encoded(judge(r)))
        write(ROOT/'tasks'/(i+'.md'),encoded(task(r)))
        marker="●" if i in PUBLIC else ""
        p=r["photos"][0]
        href=f"inputs/{i}/target.jpg" if p["bundled"] else p["page"]
        count=sum(p["bundled"] for p in r["photos"])
        cases.append(f"| {i} {marker} | **{r['title']}**<br>{r['name']} · {r['frame']}<br>{r['subject']} | [主图](<{href}>)<br>{count}/3 | [![{i}](previews/{i}.jpg)](inputs/{i}/starter.blend) | [任务](tasks/{i}.md) · [白模](inputs/{i}/starter.blend) · [裁判](judges/{i}.md) |")
    write(ROOT/'CASES.md',encoded("\n".join(cases)+"\n"))
    for i,r in ALL_CASES.items():
        for p in r['photos']:
            if p['bundled']:
                f=ROOT/'inputs'/i/p['file']
                assert digest(f.read_bytes())==p['sha256'],f

    for i,r in CATALOG.items():
        folder=ROOT/'inputs'/i
        assert len(r['checks'])==3 and len(r['photos'])==3
        files={"TASK.md":encoded(task(r)),"CREDITS.md":encoded(credits(r))}
        for name,p in zip(PHOTOS,r['photos']):
            assert p['file']==name and p["page"].startswith("https://")
            data=(folder/name).read_bytes()
            assert data.startswith(b'\xff\xd8') and digest(data)==p['sha256'] and digest(data) not in seen
            files[name]=data
            seen.add(p["sha256"])
        starter=(folder/'starter.blend').read_bytes()
        assert len(starter)>8192
        assert (ROOT/'previews'/(i+'.jpg')).is_file()
        write(ROOT/'judges'/(i+'.md'),encoded(judge(r)))
        unpacked={}
        for track in TRACKS:
            z=ROOT/'packs'/f'{i}-{track}.zip'
            pack=files.copy()
            if track=="white":pack["starter.blend"]=starter
            write(z,archive(pack))
            with zipfile.ZipFile(z) as fd:
                assert fd.testzip() is None and len(fd.namelist())==len(pack)
                unpacked[track]={n:fd.read(n) for n in fd.namelist()}
                assert unpacked[track]==pack
            rows.append([i,r["name"],track,z.name,digest(z.read_bytes()),digest(starter) if track=="white" else "",digest(encoded(judge(r)))])
        assert unpacked["white"].pop("starter.blend")==starter
        assert unpacked["white"]==unpacked["scratch"]
    assert len(seen)==3*len(CATALOG) and len(rows)==2*len(CATALOG)
    output=io.StringIO()
    w=csv.writer(output,lineterminator="\n")
    w.writerow(["case","building","track","archive","archive_sha256","white_sha256","judge_sha256"])
    w.writerows(rows)
    frozen=ROOT/'release.csv'
    if frozen.exists():
        with frozen.open(encoding="utf-8",newline="") as f:
            expected=[r for r in list(csv.reader(f))[1:] if r[0] in CATALOG]
        if expected!=rows:raise ValueError("Frozen package or prompt changed. Review before issuing another release.")
    write(ROOT/'manifest.csv',encoded(output.getvalue()))
    write(ROOT/'CREDITS.md',encoded("\n".join(credits_all)))
    print(f"Verified {SUITE}: {len(CATALOG)} cases, {len(seen)} distinct task photos, {len(rows)} archives. Pairwise difference: starter.blend only.")
if __name__=="__main__":build()
