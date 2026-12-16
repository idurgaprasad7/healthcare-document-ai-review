"""Simulate scanned pages (skew, noise, blur) and run Tesseract OCR with word confidence."""
import os, json, subprocess, random, glob
import cv2, numpy as np, pytesseract
random.seed(11); np.random.seed(11)
def scan(pdf, out_png):
    base=out_png[:-4]; subprocess.run(["pdftoppm","-r","150","-gray","-singlefile","-png",pdf,base],check=True)
    img=cv2.imread(out_png,0); h,w=img.shape
    M=cv2.getRotationMatrix2D((w/2,h/2),random.uniform(-1.5,1.5),1.0)
    img=cv2.warpAffine(img,M,(w,h),borderValue=255)
    img=cv2.GaussianBlur(img,(3,3),0)
    noise=np.random.normal(0,14,img.shape); img=np.clip(img+noise,0,255).astype(np.uint8)
    cv2.imwrite(out_png,img); return out_png
def ocr(png):
    d=pytesseract.image_to_data(cv2.imread(png,0),output_type=pytesseract.Output.DICT,config="--psm 4")
    words=[(t,float(c)) for t,c in zip(d["text"],d["conf"]) if t.strip()]
    text=pytesseract.image_to_string(cv2.imread(png,0),config="--psm 4")
    conf=round(sum(c for _,c in words if c>=0)/max(1,len(words)),1)
    return text,conf
if __name__=="__main__":
    res=[]
    for pdf in sorted(glob.glob("data/pdf/*.pdf")):
        png=scan(pdf,"data/scan/"+os.path.basename(pdf)[:-4]+".png"); t,c=ocr(png)
        res.append({"file":os.path.basename(pdf),"ocr_text":t,"ocr_conf":c})
    json.dump(res,open("data/ocr.json","w"),indent=1); print(len(res),"pages, mean OCR conf",round(sum(r['ocr_conf'] for r in res)/len(res),1))
