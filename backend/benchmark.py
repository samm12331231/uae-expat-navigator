"""Synthetic paired English/Arabic page retrieval regression benchmark."""
from backend.evaluate import PAIRS,rerank
from backend.search import search,embed
import math,os,statistics,time,json,sys

EXTRA=[
 ('permit_family',2,'Fees for family residence','كم رسوم إقامة الأسرة؟'),
 ('permit_student',2,'Fees for a student residence visa','شو رسوم إقامة الطالب؟'),
 ('permit_owner',2,'Fees for residence as a property owner','كم رسوم إقامة مالك العقار؟'),
 ('permit_private_sector',2,'Cost of private sector residence','كم تكلفة إقامة القطاع الخاص؟'),
 ('virtual_work_residence',2,'Fees for a virtual work residence permit','كم رسوم إقامة العمل عن بعد؟'),
 ('visa_status_change',2,'Cost to amend visa status','شو رسوم تعديل الوضع؟'),
 ('work_permit_golden_visa',2,'Golden Visa work permit employee conditions','ما شروط العامل لتصريح عمل حامل الإقامة الذهبية؟'),
 ('work_permit_overseas',3,'Validity of an overseas work permit','كم مدة تصريح استقدام عامل من الخارج؟'),
 ('work_permit_mission',2,'Conditions for a mission work permit','شو شروط تصريح عمل مهمة؟'),
 ('work_permit_overseas',2,'Requirements for establishments hiring workers overseas','ما شروط المنشأة لاستقدام عمال من الخارج؟'),
 ('service_details',4,'Licence exchange rules for Romania','شروط استبدال رخصة قيادة رومانية'),
 ('service_details',5,'Does a Japanese driving licence need translation for exchange?','هل أحتاج ترجمة رخصة القيادة اليابانية لاستبدالها؟')]
PREFIXES=[['','Dubai UAE: ','Please clarify: ','Which official page covers this? ','Help me check this: '],['','في الإمارات، ','ممكن توضح لي، ','وين أحصل هالمعلومة؟ ','أريد معرفة التالي، ']]

def cases(lang):
    for suffix,page,en,ar in PAIRS+EXTRA:
        for prefix in PREFIXES[lang]:
            yield prefix+(en,ar)[lang],suffix+'.pdf',page

def run(remote=False):
    embed(['warmup'])
    for lang in [0,1]:
        ranks=[];elapsed=[];calls=0
        for question,suffix,page in cases(lang):
            search.cache_clear()
            start=time.perf_counter()
            docs=search(question.lower(),50)
            if remote and len(docs)>1 and docs[0]['score']-docs[1]['score']<0.005:
                docs=rerank(os.environ['COHERE_API_KEY'],question,docs[:6])+docs[6:]
                calls+=1
            elapsed.append(1000*(time.perf_counter()-start))
            ranks.append(next((i for i,d in enumerate(docs,1) if d['source'].endswith(suffix) and d['page']==page),0))
            if remote:time.sleep(7)
        print(('English','Arabic')[lang],len(ranks),sum(r==1 for r in ranks),round(statistics.mean(1/r if 0<r<=10 else 0 for r in ranks),3),round(statistics.mean(1/math.log2(r+1) if 0<r<=10 else 0 for r in ranks),3),sum(r>0 for r in ranks),round(statistics.median(elapsed),1),calls)
if __name__=='__main__':run('--cascade' in sys.argv)
