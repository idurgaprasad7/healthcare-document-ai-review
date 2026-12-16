"""Classify document type with confidence + evidence, extract key fields, route low-confidence items to human review."""
import json, re, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
REVIEW_THRESHOLD=0.60
# Small ICD-10 reference subset for the demo; in production load the full CMS ICD-10-CM code file.
ICD10_REF={"E11.9","I10","J45.909","M54.5","N18.3","F41.1","F41.9","E78.5","Z00.00","R51.9","J06.9","K21.9"}
PAT={
 "member_id":r"\bM\s?\d{8}\b",
 "npi":r"\b1\d{9}\b",
 "date":r"\b\d{2}/\d{2}/2026\b",
 "icd10":r"\b[A-Z]\d{2}(?:\.\d{1,3})?\b",
 "amount":r"\$\s?\d[\d,]*\.\d{2}",
}
NAME=r"(?:Patient Name|Member Name|Patient|Re)\s*[:;]\s*([A-Z][a-z]+ [A-Z][a-z]+)"
def extract(text):
    out={}
    for k,p in PAT.items():
        m=re.search(p,text)
        if m: out[k]={"value":m.group(0).replace(" ",""),"evidence":text[max(0,m.start()-30):m.end()+5].strip()}
    m=re.search(r"ICD-?10\)?\s*[:;]?\s*\)?\s*:?\s*([A-Z0-9][0-9OIl]{1,2}(?:\.\d{1,3})?)\b",text)
    if m:
        code=m.group(1); fix={"1":"I","0":"O","5":"S","8":"B"}
        if code[0].isdigit() and len(code.split(".")[0])==3: code=fix.get(code[0],code[0])+code[1:]
        if re.fullmatch(r"[A-Z]\d{2}(?:\.\d{1,3})?",code): out["icd10"]={"value":code,"evidence":m.group(0)}
        else: out.pop("icd10",None)
    m=re.search(NAME,text)
    if m: out["patient_name"]={"value":m.group(1),"evidence":m.group(0)}
    return out
def main():
    gt={r["file"]:r for r in json.load(open("data/ground_truth.json"))}
    ocr=json.load(open("data/ocr.json")); X=[o["ocr_text"] for o in ocr]; y=np.array([gt[o["file"]]["label"] for o in ocr])
    elig={r["member_id"]:r["patient_name"] for r in gt.values()}  # simulated payer eligibility file
    pred=np.empty(len(y),dtype=object); conf=np.zeros(len(y)); ev=[None]*len(y)
    for tr,te in StratifiedKFold(5,shuffle=True,random_state=0).split(X,y):
        vec=TfidfVectorizer(ngram_range=(1,2),min_df=1,sublinear_tf=True,stop_words="english",token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b"); Xt=vec.fit_transform([X[i] for i in tr])
        clf=LogisticRegression(max_iter=2000,C=4).fit(Xt,y[tr]); Xe=vec.transform([X[i] for i in te]); P=clf.predict_proba(Xe)
        names=np.array(vec.get_feature_names_out())
        for j,i in enumerate(te):
            k=P[j].argmax(); pred[i]=clf.classes_[k]; conf[i]=P[j][k]
            row=Xe[j].toarray()[0]*clf.coef_[k]; top=names[np.argsort(row)[::-1][:3]]; ev[i]=[t for t in top if row[list(names).index(t)]>0]
    acc=(pred==y).mean()
    fields=["member_id","npi","date","icd10","amount","patient_name"]; hit=tot=0; per={f:[0,0] for f in fields}
    results=[]
    for i,o in enumerate(ocr):
        g=gt[o["file"]]; ex=extract(o["ocr_text"])
        for f in fields:
            if f in g:
                tot+=1; per[f][1]+=1
                ok=f in ex and ex[f]["value"].replace(" ","")==g[f].replace(" ","")
                hit+=ok; per[f][0]+=ok
        issues=[f"{f} not extracted" for f in fields if f in g and f not in ex]
        if "icd10" in ex and ex["icd10"]["value"] not in ICD10_REF: issues.append("icd10 not in reference code set")
        if "member_id" in ex and "patient_name" in ex and elig.get(ex["member_id"]["value"]) not in (None, ex["patient_name"]["value"]): issues.append("name does not match eligibility file")
        review=bool(issues) or conf[i]<REVIEW_THRESHOLD or len([f for f in fields if f in g and f not in ex])>0
        results.append({"file":o["file"],"label":g["label"],"predicted":pred[i],"confidence":round(float(conf[i]),3),"evidence":ev[i],"fields":ex,"ocr_conf":o["ocr_conf"],"needs_review":bool(review),"issues":issues})
    json.dump(results,open("data/results.json","w"),indent=1)
    m={"documents":len(y),"doc_types":len(set(y)),"classification_accuracy":round(float(acc),3),"field_exact_match":round(hit/tot,3),"fields_checked":tot,
       "per_field":{f:round(a/b,3) for f,(a,b) in per.items()},"routed_to_review":int(sum(r["needs_review"] for r in results)),"mean_ocr_conf":round(np.mean([o["ocr_conf"] for o in ocr]),1)}
    json.dump(m,open("data/metrics.json","w"),indent=1); print(json.dumps(m,indent=1))
if __name__=="__main__": main()
