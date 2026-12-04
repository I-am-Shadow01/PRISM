"""Run reproducible AI-assisted development diagnostics on a frozen local snapshot.
Not a human-annotated or independently held-out benchmark.
"""
import json
from collections import Counter
from pathlib import Path
import time
import hashlib
import itertools
from engine import tier_from_scores,MERGE_THRESHOLD
from prism import ROOT,DATA,cluster,classify,grams,cosine,PROTOTYPES
from semantic import Encoder
import numpy as np

LABELS = {
    "A": [0,1,3,4,5,7,10,11,12,15,18,20,21,22,25,26,27,29,33,35,36,38,39,42,43,44,46,48,49,52,53,54,55,57,58,59,63,70,72,73,74,75,79,81,88,100,101,102],
    "C": [6,9,14,31,32,37,40,65,80,103],
}
# All other titles are B; borderline judgments require independent review.
PAIR_GROUPS = [[1,10],[5,36,74],[6,14],[7,72],[11,25],[15,59],[26,35],[33,63],[39,70]]

def scores(gold,pred):
    result={}
    for tier in "ABC":
        tp=sum(a==b==tier for a,b in zip(gold,pred))
        fp=sum(a!=tier and b==tier for a,b in zip(gold,pred))
        fn=sum(a==tier and b!=tier for a,b in zip(gold,pred))
        p=tp/(tp+fp) if tp+fp else 0
        r=tp/(tp+fn) if tp+fn else 0
        result[tier]={"precision":round(p,4),"recall":round(r,4),"f1":round(2*p*r/(p+r),4) if p+r else 0}
    return {"macroF1":round(sum(x["f1"] for x in result.values())/3,4),
            "falseSuppressionRate":sum(a=="A" and b=="C" for a,b in zip(gold,pred))/max(gold.count("A"),1),
            "perClass":result,"predictions":dict(Counter(pred))}

def main():
    frozen=json.loads((DATA/"baseline-events.json").read_text(encoding="utf-8"))["events"]
    assert len(frozen)==104, "Wrong development snapshot"
    titles=[x["title"] for x in frozen]
    gold=[next((k for k,ids in LABELS.items() if i in ids),"B") for i in range(len(titles))]
    print("Labels:",Counter(gold))
    start=time.perf_counter()
    enc=Encoder()
    vec=enc.encode(titles)
    prototypes=[t for tier in "ABC" for t in PROTOTYPES[tier]]
    pvec=enc.encode(prototypes)
    sims=vec@pvec.T
    sizes=[len(PROTOTYPES[t]) for t in "ABC"]
    vals=np.column_stack([sims[:,sum(sizes[:i]):sum(sizes[:i+1])].max(axis=1) for i in range(3)])
    best=np.argmax(vals,axis=1)
    pred=["ABC"[i] for i in best]
    print("Encoding seconds:",round(time.perf_counter()-start,3))
    print("Lexical:",json.dumps(scores(gold,[classify(t)[0] for t in titles])))
    print("Semantic raw:",json.dumps(scores(gold,pred)))
    gated=[tier_from_scores(v)[0] for v in vals]
    report={"snapshotSha256":hashlib.sha256((DATA/"baseline-events.json").read_bytes()).hexdigest(),"n":len(gold),"labels":dict(Counter(gold)),"lexical":scores(gold,[classify(t)[0] for t in titles]),"semanticRaw":scores(gold,pred),"semanticGated":scores(gold,gated),"note":"AI-assisted development labels; thresholds tuned on these same examples, not independent evaluation."}
    expected={tuple(sorted(pair)) for group in PAIR_GROUPS for pair in itertools.combinations(group,2)}
    detected={(i,j) for i,j in itertools.combinations(range(len(titles)),2) if float(vec[i]@vec[j])>=MERGE_THRESHOLD}
    report["pairDiagnostic"]={"knownPairs":len(expected),"detectedKnown":len(expected&detected),"otherDetected":len(detected-expected),"note":"Known likely same-event pairs; other pairs not exhaustively annotated. Not clustering F1."}
    print(json.dumps(report))
    (DATA/"diagnostic-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    np.savez_compressed(DATA/"diagnostic-vectors.npz",vectors=vec,classification=vals)
    (DATA/"diagnostic-labels.json").write_text(json.dumps({"labels":[{"id":x["id"],"tier":g} for x,g in zip(frozen,gold)],"pairGroups":[[frozen[i]["id"] for i in group] for group in PAIR_GROUPS],"annotation":"Single AI assistant, headline-only, development diagnostic; not human ground truth."},indent=2),encoding="utf-8")

if __name__=="__main__":
    main()
