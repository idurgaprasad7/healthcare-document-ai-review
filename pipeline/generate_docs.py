"""Generate synthetic (fake) healthcare documents. No real patient data."""
import random, os, sys
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
random.seed(7)
FIRST=["James","Maria","Robert","Linda","David","Susan","Ahmed","Priya","Kevin","Rosa","Daniel","Grace","Victor","Nina","Omar","Elena"]
LAST=["Carter","Nguyen","Patel","Lopez","Kim","Brown","Garcia","Singh","Miller","Davis","Ortiz","Chen","Wilson","Reyes","Shah","Moore"]
PAYERS=["Blue Shield Health","UnitedCare","Aetna Plus","Cigna Select","Humana Gold"]
DX=[("E11.9","Type 2 diabetes"),("I10","Hypertension"),("J45.909","Asthma"),("M54.5","Low back pain"),("N18.3","Chronic kidney disease"),("F41.1","Anxiety disorder")]
CPT=[("99213","Office visit"),("80053","Metabolic panel"),("72148","MRI lumbar spine"),("93000","ECG"),("97110","Therapeutic exercise")]
def rd(): return f"{random.randint(1,12):02d}/{random.randint(1,28):02d}/2026"
def person(): return f"{random.choice(FIRST)} {random.choice(LAST)}"
def mid(): return f"M{random.randint(10000000,99999999)}"
def npi(): return str(random.randint(1000000000,1999999999))
def amt(): return f"${random.randint(80,4800)}.{random.randint(0,99):02d}"
def doc(kind):
    p,m,d=person(),mid(),rd(); dx=random.choice(DX); c=random.choice(CPT); pay=random.choice(PAYERS); n=npi()
    f={"patient_name":p,"member_id":m,"date":d,"npi":n,"icd10":dx[0]}
    if kind=="claim":
        a=amt(); f["amount"]=a
        L=["HEALTH INSURANCE CLAIM FORM",f"Payer: {pay}",f"Patient Name: {p}",f"Member ID: {m}",f"Date of Service: {d}",f"Rendering Provider NPI: {n}",f"Diagnosis Code (ICD-10): {dx[0]} {dx[1]}",f"Procedure (CPT): {c[0]} {c[1]}",f"Total Charge: {a}","Signature of physician or supplier on file."]
    elif kind=="prior_auth":
        L=["PRIOR AUTHORIZATION REQUEST",f"Health Plan: {pay}",f"Member Name: {p}",f"Member ID: {m}",f"Request Date: {d}",f"Requesting Provider NPI: {n}",f"Diagnosis (ICD-10): {dx[0]} {dx[1]}",f"Requested Service (CPT): {c[0]} {c[1]}","Urgency: "+random.choice(["Standard","Expedited"]),"Clinical justification attached. Medical necessity review requested."]
    elif kind=="lab_report":
        L=["LABORATORY REPORT",f"Patient: {p}",f"Patient ID: {m}",f"Collection Date: {d}",f"Ordering Provider NPI: {n}",f"Clinical Indication (ICD-10): {dx[0]} {dx[1]}",f"Glucose: {random.randint(70,240)} mg/dL  Reference 70-99",f"Creatinine: {round(random.uniform(0.6,2.4),2)} mg/dL  Reference 0.6-1.3",f"HbA1c: {round(random.uniform(4.8,10.5),1)} %","Specimen: Serum. Results verified by lab director."]
    elif kind=="referral":
        L=["REFERRAL LETTER",f"Date: {d}",f"Re: {p}",f"Member ID: {m}",f"Referring Provider NPI: {n}",f"Diagnosis (ICD-10): {dx[0]} {dx[1]}","Dear Colleague,",f"I am referring this patient to {random.choice(['Cardiology','Endocrinology','Nephrology','Orthopedics','Behavioral Health'])} for evaluation and management.","Please see the attached history and recent results. Thank you for seeing this patient."]
    else:
        L=["DISCHARGE SUMMARY",f"Patient: {p}",f"MRN / Member ID: {m}",f"Discharge Date: {d}",f"Attending Physician NPI: {n}",f"Principal Diagnosis (ICD-10): {dx[0]} {dx[1]}","Hospital Course: patient admitted, treated and stabilized.","Discharge Medications reviewed with patient.","Follow-up with primary care within 7 days."]
    return L,f
KINDS=["claim","prior_auth","lab_report","referral","discharge_summary"]
def main(n_per=20,out="data"):
    import json; rows=[]
    for k in KINDS:
        for i in range(n_per):
            L,f=doc(k); fn=f"{k}_{i:03d}.pdf"; c=canvas.Canvas(os.path.join(out,"pdf",fn),pagesize=letter)
            y=740; c.setFont("Helvetica-Bold",15); c.drawString(72,y,L[0]); c.setFont("Helvetica",11)
            for line in L[1:]: y-=24; c.drawString(72,y,line)
            c.save(); rows.append({"file":fn,"label":k,**f})
    json.dump(rows,open(os.path.join(out,"ground_truth.json"),"w"),indent=1); print(len(rows),"docs")
if __name__=="__main__": main(int(sys.argv[1]) if len(sys.argv)>1 else 20)
