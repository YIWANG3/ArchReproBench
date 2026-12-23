"""Package and independently read back all paired tasks. Uses only the stdlib."""
import argparse,csv,hashlib,zipfile,io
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

def public_bundle(header,rows):
    """Export only complete public pairs, even on an organizer's full checkout."""
    subset=[row for row in rows if row[0] in PUBLIC]
    assert [(row[0],row[2]) for row in subset]==[(i,t) for i in PUBLIC for t in TRACKS]
    manifest=io.StringIO()
    csv.writer(manifest,lineterminator="\n").writerows([header,*subset])
    files={
        "manifest.csv":encoded(manifest.getvalue()),
        "CREDITS.md":encoded("\n".join(credits(r) for r in PUBLIC.values())),
        "README.md":encoded(
            "# ArchReproBench · public22-v1\n\n"
            "22 座建筑，每题提供从零建模和白模起步两份 ZIP。只复刻 target.jpg 的完整取景，另外两张仅供观察。仅将分配到的一份 ZIP 提供给参测者。"
            "judges 文件夹和 manifest.csv 留给组织方。每张实拍的来源和使用条件见 CREDITS.md。\n\n"
            "Give each participant only their assigned ZIP. Keep the judge prompts and "
            "the SHA-256 manifest with the organizer. See CREDITS.md for individual photo terms.\n\n"
            "[Project and scoring tools](https://github.com/YIWANG3/ArchReproBench)\n")
    }
    for i,_,track,name,sha,_,judge_sha in subset:
        assert name==f"{i}-{track}.zip"
        task_zip=(ROOT/"packs"/name).read_bytes()
        prompt=encoded(judge(PUBLIC[i]))
        assert digest(task_zip)==sha and digest(prompt)==judge_sha
        files["packs/"+name]=task_zip
        files["judges/"+i+".md"]=prompt
    out=ROOT/"packs"/"ArchReproBench-public22-v1.zip"
    write(out,archive(files))
    with zipfile.ZipFile(out) as z:
        assert z.namelist()==list(files) and all(z.read(n)==b for n,b in files.items())
    print(f"Public bundle verified: {out.name}, {len(subset)} task archives, SHA-256 {digest(out.read_bytes())}")

def build(bundle=False):
    seen=set()
    rows=[]
    credits_all=["# Reference photographs / 实拍来源与许可\n\nPhotos remain under their individual terms. Links identify the creators and source pages. Bundled copies are unchanged source renditions, including renditions supplied by Wikimedia Commons and Flickr. These terms apply to the individual photographs. The three demo references repeat case 03.\n"]
    cases=["# 24 cases / 建筑目录\n","只复刻 target.jpg 的全幅。辅图仅用于看结构与材质。**●** 标出公开版的 22 题，每题附三张实拍。[署名与许可](CREDITS.md)逐图列出。17 和 21 保留原定内景，开放许可实拍待补。全部 24 题均提供可编辑的起步白模，预览仅示意体量。\n","| ID | 建筑与主机位 | 实拍 | 起步体量 | 材料 |","| --- | --- | --- | --- | --- |"]
    table=io.StringIO()
    tsv=csv.writer(table,delimiter="\t",lineterminator="\n")
    fields=("id","name","title","place","frame","subject")
    tsv.writerow([*fields,"bundled_photos","public22-v1","target_view","ref1_guide","ref2_guide","checks"])
    for i,r in ALL_CASES.items():
        credits_all.append(credits(r))
        write(ROOT/'judges'/(i+'.md'),encoded(judge(r)))
        write(ROOT/'tasks'/(i+'.md'),encoded(task(r)))
        marker="●" if i in PUBLIC else ""
        p=r["photos"][0]
        href=f"inputs/{i}/target.jpg" if p["bundled"] else p["page"]
        count=sum(p["bundled"] for p in r["photos"])
        tsv.writerow([*(r[k] for k in fields),count,int(i in PUBLIC),*r["views"]," | ".join(r["checks"])])
        refs=" · ".join(f"[辅{j}](inputs/{i}/{q['file']})" for j,q in enumerate(r["photos"][1:],1) if q['bundled'])
        links=f"[复刻主图](<{href}>) · {refs}" if refs else f"[来源](<{href}>) · 待授权"
        cases.append(f"| {i} {marker} | **{r['title']}**<br>{r['name']} · {r['frame']}<br>{r['views'][0]} | {links}<br>{count}/3 | [![{i}](previews/{i}.jpg)](inputs/{i}/starter.blend) | [任务](tasks/{i}.md) · [白模](inputs/{i}/starter.blend) · [裁判](judges/{i}.md) |")
    write(ROOT/'cases.tsv',encoded(table.getvalue()))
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
    header=["case","building","track","archive","archive_sha256","white_sha256","judge_sha256"]
    w.writerow(header)
    w.writerows(rows)
    frozen=ROOT/'release.csv'
    if frozen.exists():
        with frozen.open(encoding="utf-8",newline="") as f:
            expected=[r for r in list(csv.reader(f))[1:] if r[0] in CATALOG]
        if expected!=rows:raise ValueError("Frozen package or prompt changed. Review before issuing another release.")
    write(ROOT/'manifest.csv',encoded(output.getvalue()))
    write(ROOT/'CREDITS.md',encoded("\n".join(credits_all)))
    print(f"Verified {SUITE}: {len(CATALOG)} cases, {len(seen)} distinct task photos, {len(rows)} archives. Pairwise difference: starter.blend only.")
    if bundle:public_bundle(header,rows)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-zip",action="store_true",help="Also package the 22 public cases into one organizer archive")
    build(parser.parse_args().public_zip)
