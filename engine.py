"""Semantic classification and conservative event clustering; cached local inference."""
import hashlib
import sqlite3
import datetime as dt
import numpy as np
from prism import DATA, PROTOTYPES, grams, cosine, alert_key, reference_key, capped_tier
from semantic import Encoder, REV
from source_evidence import (attach as attach_evidence, CONTEXT_IDS, QUAKE_IDS, quake_observation, same_quake)

MODEL = "multilingual-e5-small-q8:" + REV
NOISE_MARGIN = .035
MERGE_THRESHOLD = .92
RELATED_THRESHOLD = .87
RELATED_LEXICAL_MIN = .35
CATEGORIES = {
    "การเมืองและนโยบาย":"การเลือกตั้ง รัฐสภา นโยบายสาธารณะ การบริหารประเทศ",
    "กฎหมายและสิทธิ":"กฎหมาย ศาล สิทธิมนุษยชน สิทธิประชาชน การตรวจสอบทุจริต",
    "เศรษฐกิจ":"เศรษฐกิจ เงินเฟ้อ การเงิน ตลาดแรงงาน ค่าแรง ธุรกิจ ค่าครองชีพ",
    "วิทยาศาสตร์และเทคโนโลยี":"วิทยาศาสตร์ งานวิจัย เทคโนโลยี นวัตกรรม ปัญญาประดิษฐ์",
    "การศึกษาและโอกาส":"โรงเรียน มหาวิทยาลัย ทุนการศึกษา การสอบ การสมัครงาน",
    "สุขภาพ":"โรค การแพทย์ สาธารณสุข ยา การป้องกันโรค",
    "สิ่งแวดล้อมและพลังงาน":"สิ่งแวดล้อม มลพิษ น้ำ อากาศ ป่าไม้ พลังงาน ไฟฟ้า",
    "ความปลอดภัย":"ภัยพิบัติ เตือนภัย อุบัติเหตุ อาชญากรรม หลอกลวง ความปลอดภัย",
    "ต่างประเทศ":"เหตุการณ์ต่างประเทศ การทูต ความสัมพันธ์ระหว่างประเทศ สงคราม",
    "กีฬา":"กีฬา การแข่งขัน นักกีฬา ฟุตบอล มวย ผลการแข่งขัน",
    "สังคมและวัฒนธรรม":"วัฒนธรรม ชีวิตประจำวัน ชุมชน บันเทิง ดนตรี กิจกรรม",
}

class CachedEncoder:
    def __init__(self):
        DATA.mkdir(exist_ok=True)
        self.db=sqlite3.connect(DATA/"embeddings.sqlite3")
        self.db.execute("CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, vector BLOB NOT NULL)")
        self.encoder=None
        self.hits=0
        self.misses=0

    @staticmethod
    def decode(blob):
        # Reject truncated, non-finite or implausible cached vectors as misses.
        if not isinstance(blob,(bytes,bytearray,memoryview)) or len(blob)!=384*4:
            return None
        try:
            vector=np.frombuffer(blob,dtype="<f4")
        except (TypeError,ValueError):
            return None
        if vector.shape!=(384,) or not np.isfinite(vector).all():
            return None
        norm=float(np.linalg.norm(vector))
        return vector if 0.5<=norm<=1.5 else None

    def encode(self,texts):
        keys=[hashlib.sha256((MODEL+"\0"+t).encode()).hexdigest() for t in texts]
        found={}
        missing={}
        for key,t in zip(keys,texts):
            if key in found or key in missing:
                continue
            row=self.db.execute("SELECT vector FROM embeddings WHERE key=?",(key,)).fetchone()
            vector=self.decode(row[0]) if row is not None else None
            if vector is not None:
                found[key]=vector
                self.hits+=1
                continue
            missing[key]=t
        if missing:
            if self.encoder is None:
                self.encoder=Encoder()
            vectors=self.encoder.encode(list(missing.values()))
            self.misses+=len(missing)
            with self.db:
                for key,v in zip(missing,vectors):
                    found[key]=v
                    self.db.execute("INSERT OR REPLACE INTO embeddings VALUES (?,?)",(key,v.astype("<f4").tobytes()))
                count=self.db.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]
                if count>50000:
                    self.db.execute("DELETE FROM embeddings WHERE rowid IN (SELECT rowid FROM embeddings ORDER BY rowid LIMIT ?)",(count-50000,))
        return np.stack([found[key] for key in keys]) if keys else np.empty((0,384),dtype=np.float32)

    def close(self):
        self.db.close()

def tier_from_scores(values):
    a,b,c=map(float,values)
    if c-max(a,b)>=NOISE_MARGIN:
        return "C","ภาษาของพาดหัวใกล้เคียงข่าวส่วนบุคคล/เนื้อหาคุณค่าสาธารณะต่ำอย่างชัดเจน"
    if c>=max(a,b):
        return ("A" if a>=b else "B"),"โมเดลยังไม่แน่ใจเรื่องคุณค่า จึงไม่กรองออก"
    if a>=b:
        return "A","พาดหัวมีลักษณะใกล้เคียงข้อมูลที่ส่งผลต่อสาธารณะหรือการตัดสินใจ"
    return "B","พาดหัวใกล้เคียงข้อมูลทั่วไปหรือบริบทเฉพาะกลุ่ม"

def recent(published,now,hours=72):
    if not published: return False
    try:
        age=(now-dt.datetime.fromisoformat(published)).total_seconds()
        return -3600<=age<=hours*3600
    except (TypeError,ValueError):
        return False

def _news_link_overlap(left, right):
    # Topic similarity alone produced cross-links between unrelated outages.
    # Require a conservative wording signal as well; this still is not proof
    # that the two cards are about the same event or corroborate each other.
    return cosine(left, right) >= RELATED_LEXICAL_MIN


def _related_groups(semantic, membership, compatible, count):
    """Keep the same qualifying maxima; avoid scanning event pairs in Python."""
    related = [dict() for _ in range(count)]
    for i, similarities in enumerate(semantic):
        a = membership[i]
        # Rows are float32; the exact Python float test below preserves the
        # old threshold even at the representation boundary.
        for j in np.flatnonzero(similarities[i+1:] >= RELATED_THRESHOLD) + i + 1:
            b = membership[j]
            score = float(similarities[j])
            if a != b and score >= RELATED_THRESHOLD and score > related[a].get(b, 0) and compatible(i, j):
                related[a][b] = related[b][a] = score
    return related

def build(articles):
    if not articles: return [], {"model":MODEL,"cacheHits":0,"cacheMisses":0}
    now=dt.datetime.now(dt.timezone.utc)
    rows=sorted(articles,key=lambda a:(a["published"] or "",a["id"]),reverse=True)
    titles=[a["title"] for a in rows]
    labels=[t for tier in "ABC" for t in PROTOTYPES[tier]]
    categories=list(CATEGORIES)
    encoder=CachedEncoder()
    try:
        vec=encoder.encode(titles)
        proto=encoder.encode(labels)
        cat=encoder.encode(list(CATEGORIES.values()))
        stats={"model":MODEL,"cacheHits":encoder.hits,"cacheMisses":encoder.misses}
    finally:
        encoder.close()
    sims=vec@proto.T
    sizes=[len(PROTOTYPES[t]) for t in "ABC"]
    values=np.column_stack([sims[:,sum(sizes[:i]):sum(sizes[:i+1])].max(axis=1) for i in range(3)])
    category_values=vec@cat.T
    semantic=vec@vec.T
    lexical=[grams(t) for t in titles]
    # A generic alert title is not an event identity. Only explicit CAP
    # references may connect official notices, even when areas overlap.
    parents={}
    def root(x):
        parents.setdefault(x,x)
        while parents[x]!=x:
            x=parents[x]
        return x
    for a in rows:
        alert=a.get("alert",{})
        ident=alert_key(alert)
        if not ident:continue
        for ref in (alert.get("references") or "").split():
            key=reference_key(ref)
            if key:parents[root(ident)]=root(key)
    timestamps=[dt.datetime.fromisoformat(a["published"]) if a["published"] else None for a in rows]
    def compatible(i,j):
        a,b=rows[i],rows[j]
        if a.get("alert") or b.get("alert"):
            ai=alert_key(a.get("alert",{}))
            bi=alert_key(b.get("alert",{}))
            return bool(ai and bi and root(ai)==root(bi))
        # Never merge an unknown-time item with a different title.
        if not a["published"] or not b["published"]:
            return a["title"]==b["title"]
        return abs((timestamps[i]-timestamps[j]).total_seconds())<=172800
    observations = [quake_observation(row) for row in rows]
    def merge_compatible(i, j):
        a, b = rows[i], rows[j]
        if a.get("sourceId") in QUAKE_IDS or b.get("sourceId") in QUAKE_IDS:
            return same_quake(observations[i], observations[j])
        if a.get("sourceId") in CONTEXT_IDS or b.get("sourceId") in CONTEXT_IDS:
            return a["id"] == b["id"]
        return compatible(i, j)

    groups=[]
    for i in range(len(rows)):
        matches=[]
        for g,indices in enumerate(groups):
            if not all(merge_compatible(i,j) for j in indices): continue
            if all((rows[i].get("alert") or observations[i] is not None or semantic[i,j]>=MERGE_THRESHOLD or cosine(lexical[i],lexical[j])>=.72) for j in indices):
                matches.append((min(float(semantic[i,j]) for j in indices),g))
        if matches: groups[max(matches)[1]].append(i)
        else: groups.append([i])
    events=[]
    for group in groups:
        first=rows[group[0]]
        candidates=[tier_from_scores(values[i]) for i in group]
        # A single public-interest report protects a group against suppression.
        tier="A" if any(t=="A" for t,_ in candidates) else "C" if all(t=="C" for t,_ in candidates) else "B"
        reason=next(r for t,r in candidates if t==tier)
        is_active=any(rows[i].get("alert",{}).get("state")=="active" for i in group)
        if is_active:
            tier="A"
            reason="ประกาศเตือนภัยจากหน่วยงานต้นทาง ยังอยู่ในช่วงเวลาที่ประกาศระบุ"
        else:
            capped=capped_tier(tier,[rows[i] for i in group])
            if capped!=tier:
                tier=capped
                reason=next((r for t,r in candidates if t==tier),"ข้อมูลบริบทจากแหล่งข้อมูลเสริม")
        relevant=any(recent(rows[i]["published"],now) for i in group) or is_active
        category_scores=category_values[group].max(axis=0)
        ordered=np.argsort(-category_scores)
        topics=[categories[int(ordered[0])]]
        if category_scores[ordered[0]]-category_scores[ordered[1]]<.015:
            topics.append(categories[int(ordered[1])])
        # Transparent provisional utility, not probability or source reliability.
        margin=max(float(values[i,0]-max(values[i,1],values[i,2])) for i in group)
        hours=72
        if first["published"]:
            hours=max(0,(now-dt.datetime.fromisoformat(first["published"])).total_seconds()/3600)
        freshness=max(0,1-min(hours,72)/72)*12
        utility=({"A":62,"B":30,"C":5}[tier]+max(-5,min(12,margin*160))+freshness+18*is_active)
        cost=max(30,min(75,round(25+len(first["title"])*.18+5*min(len(group),4))))
        event={"id":first["id"],"title":first["title"],"tier":tier,"score":round(utility,2),
               "reason":reason,"costSeconds":cost,"minutes":round(cost/60,2),"sources":[rows[i] for i in group],
               "published":first["published"],"datePrecision":first.get("datePrecision"),"fresh":relevant,"categories":topics,
               "uncertainty":"จัดกลุ่มและจำแนกจากพาดหัว ไม่ได้ตรวจสอบเนื้อหาหรือความจริงของข้อกล่าวอ้าง",
               "related":[]}
        events.append(event)
    # Related candidates are explicitly distinct from merged reports.
    # Preserve existing event identifiers when coverage arrives or article order changes.
    import json
    previous=DATA/"events.json"
    if previous.exists():
        old=json.loads(previous.read_text(encoding="utf-8")).get("events",[])
        candidates=[]
        for i,e in enumerate(events):
            ids={a["id"] for a in e["sources"]}
            for j,prior in enumerate(old):
                overlap=len(ids & {a["id"] for a in prior["sources"]})
                if overlap:candidates.append((overlap,i,j))
        used_new=set()
        used_old=set()
        for _,i,j in sorted(candidates,reverse=True):
            if i not in used_new and j not in used_old:
                events[i]["id"]=old[j]["id"]
                used_new.add(i);used_old.add(j)
        # Splits can produce an id collision with the previous representative.
        reserved={events[i]["id"] for i in used_new}
        for i,e in enumerate(events):
            if i not in used_new and e["id"] in reserved:
                e["id"]=hashlib.sha256(("event:"+e["id"]).encode()).hexdigest()[:20]
    membership = [0] * len(rows)
    for group_idx, group in enumerate(groups):
        for i in group:
            membership[i] = group_idx
    def related_compatible(i, j):
        if not merge_compatible(i, j):
            return False
        # Structured notices and observations already use their own match
        # evidence, not the wording of generated headlines.
        if rows[i].get("alert") or observations[i] is not None:
            return True
        return _news_link_overlap(lexical[i], lexical[j])

    related = _related_groups(semantic, membership, related_compatible, len(groups))
    for i, candidates in enumerate(related):
        events[i]["related"]=[{"id":events[j]["id"],"title":events[j]["title"],"similarity":round(s,3)}
                              for j,s in sorted(candidates.items(), key=lambda pair: (pair[1], pair[0]), reverse=True)[:3]]
    return sorted(attach_evidence(events),key=lambda e:(e["score"],e["published"] or ""),reverse=True),stats
