"""Read anonymous consented score pairs only. Never print individual records."""
import csv
import statistics
from pathlib import Path


def summarize(rows):
    pairs=[]
    seen=set()
    for row in rows:
        if set(row)!={"pair","pre","post","consent","rounds"} or row["consent"]!="yes" or row["rounds"]!="3":
            raise ValueError("Expected consent and three completed rounds")
        if row["pair"] in seen or row["pair"] not in {f"P{i:02d}" for i in range(1,11)}:
            raise ValueError("Expected unique codes P01-P10")
        seen.add(row["pair"])
        allowed={str(n) for n in range(11)}
        if row["pre"] not in allowed or row["post"] not in allowed:
            raise ValueError("Invalid score")
        x,y=int(row["pre"]),int(row["post"])
        if not (0<=x<=10 and 0<=y<=10):
            raise ValueError("Scores must be between zero and ten")
        pairs.append((x,y))
    if not pairs:
        return {"n":0,"status":"未取得成對分數"}
    if len(pairs)<5:
        return dict(n=len(pairs),status="少於五人，不顯示成績")
    return dict(n=len(pairs),pre=statistics.mean(x for x,y in pairs),
                post=statistics.mean(y for x,y in pairs),
                change=statistics.mean(y-x for x,y in pairs),
                improved=sum(y>x for x,y in pairs),
                status="少於五人" if len(pairs)<5 else "描述性統計，不推論因果")


if __name__=="__main__":
    path=Path(__file__).parent/"private"/"pairs.csv"
    if path.is_file():
        with path.open(encoding="utf-8-sig",newline="") as stream:
            print(summarize(csv.DictReader(stream)))
    else:
        print(summarize([]))

