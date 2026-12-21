from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from ast import parse,literal_eval
import json,re,csv,ast
base=Path(__file__).resolve().parents[2]
dest=base/'submission'
data=json.loads((base/'experiments/paired_models.json').read_text(encoding='utf8'))
lines=['# 兩輪查證實驗｜Prompt 與模型輸出','以下為程式記錄的資料，原始操作介面截圖另需補充。']
for v,path in [('v1','experiments/baseline_provider.py'),('v2','app/providers/configured.py')]:
    tree=parse((base/path).read_text(encoding="utf-8-sig"))
    prompt=next(literal_eval(n.value) for n in tree.body if getattr(n,'targets',None) and getattr(n.targets[0],'id','')=='INSTRUCTIONS')
    lines.extend(['\n## '+v+' 系統指令\n',prompt])
    for r in data['groups'][v]['rows']:
        if r['called']:
            lines.extend(['\n### '+r['id']+'\n','~~~json',json.dumps(r['trace'],ensure_ascii=False,indent=2),'~~~'])
first=json.loads((base/'experiments/live.json').read_text(encoding='utf8'))
cases={r["id"]:r["text"] for r in csv.DictReader((base/"experiments/cases.csv").read_text(encoding="utf-8-sig").splitlines())}
tree=parse((base/"experiments/evaluate.py").read_text(encoding="utf-8-sig"))
instruction=next(literal_eval(x.value) for x in ast.walk(tree) if isinstance(x,ast.keyword) and x.arg=="instructions")
for name in ("llm","full"):
    lines.extend(["## 第一輪 "+name, instruction if name=="llm" else "系統指令同上方 v1。"])
    for r in first["groups"][name]["rows"]:
        if r["called"]:
            trace=dict(r["trace"])
            if name=="llm":
                trace["input"]=cases[r["id"]]
            lines.extend(["### "+r["id"],"~~~json",json.dumps(trace,ensure_ascii=False,indent=2),"~~~"])
(dest/'prompts.md').write_text('\n'.join(lines),encoding='utf8')
files=['README.md','requirements.txt','live.py','tunnel.py','preview.py','start-live.cmd','.env.example','.gitignore','data/README.md']
for folder,ext in [('app',{'.py','.json','.html','.css','.js','.svg'}),('tests',{'.py','.cjs'}),('experiments',{'.json','.html','.py','.csv','.md'}),('docs',{'.sql','.md','.json'})]:
    for p in (base/folder).rglob('*'):
        if p.suffix in ext and not set(p.parts)&{'private','__pycache__'}:
            files.append(p.relative_to(base).as_posix())
def checked(z,f,name):
    content=f.read_bytes()
    if f.suffix!='.png':
        assert not re.search(rb'sk-(?:proj-)?[\w-]{20,}|C:[/\\]Users[/\\]Rain',content),name
    z.writestr(name,content)
with ZipFile(dest/'source.zip','w',ZIP_DEFLATED) as z:
    for f in sorted(files):
        checked(z,base/f,f)
with ZipFile(dest/'materials.zip','w',ZIP_DEFLATED) as z:
    for p in (dest/'assets').glob('*.png'):
        checked(z,p,'screenshots/'+p.name)
    for f in ['report.html','phase65.html','cases.csv','holdout.csv','paired_models.json','live.json']:
        checked(z,base/'experiments'/f,'experiments/'+f)
    checked(z,dest/'prompts.md','prompts.md')
    z.write(dest/'source.zip','source.zip')
for name in ['source.zip','materials.zip']:
    with ZipFile(dest/name) as z:
        assert not z.testzip()
        print(name,len(z.namelist()),(dest/name).stat().st_size)


with ZipFile(dest/"submission-kit.zip","w",ZIP_DEFLATED) as z:
    for name in ["index.html","project.pdf","materials.zip"]:
        z.write(dest/name,name)
with ZipFile(dest/"submission-kit.zip") as z:
    assert z.testzip() is None
    print(z.namelist())

