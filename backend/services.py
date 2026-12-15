"""Quick answers reviewed against government service pages, 15 December 2026."""
import re
GOLD='https://icp.gov.ae/en/services/uae-golden-residency/'
STUDENT='https://mohre.gov.ae/en/services/training-and-work-permit-for-students-2022'
TEMP='https://mohre.gov.ae/en/services/temporary-work-permits-2022'
RENEW='https://rta.ae/wps/portal/rta/ae/home/rta-services/service-details?serviceId=618'

def quick(q):
    def card(title,url,text):
        return dict(answer=text+' [1]',topic='official',tool_calls={},source_documents=[
            dict(source=title,url=url,excerpt='Official guidance checked 15 December 2026.')])
    if (re.search('golden (visa|residen)',q) and re.search('graduate|university|universities|gpa',q)
            and not re.search('masters|master’s|phd|doctoral|abroad|international|foreign|outside|cost|fee|renew|latest|new rules|work permit|abu dhabi|sharjah',q)):
        return card('GDRFA Dubai · Outstanding graduates','https://www.gdrfad.gov.ae/en/services/8ea80dad-f43e-11eb-0320-0050569629e8',
            "For Dubai’s 10-year Golden Residence route for graduates of licensed UAE bachelor’s programmes, the minimum cumulative GPA is 3.5 for a Class A university or 3.8 for Class B. You must have graduated within the last two years. GPA alone does not guarantee approval.\n\n1. Confirm the institution’s classification, graduation date and Ministry licensing. Have your degree authenticated by the Ministry of Higher Education.\n2. Check that your residence file is in Dubai. Prepare passport and residence copies and obtain ICP approval.\n3. Apply on GDRFA’s website or through an Amer centre.")
    if re.search('new rules|latest|recent|202[67]|change in|fee|cost|price|salary|nomination|documents|requirements|renewal process',q):return
    if re.search(r'golden (visa|residen)',q) and not re.search('work permit|employ|licen[cs]e',q):
        if re.fullmatch(r"(what is (the |a )?|who (can apply for|qualifies for|is eligible for) (a |the )?)?(uae |dubai )?golden (visa|residency|residence)( in (dubai|uae))?[?. ]*",q):
            return card('ICP · Golden Residency',GOLD,'Golden Residency is a long-term UAE residence route. ICP lists options for investors, entrepreneurs, exceptional talent and outstanding students or graduates. Each has different evidence requirements. Which describes you best, and are you applying in Dubai or another emirate?')
        if re.search('student|graduate|university|college',q) and not re.search(r'\d|gpa|abroad|international|foreign|how to|apply|outside|salary',q):
            return card('ICP · Outstanding students',GOLD,'ICP lists a 10-year Golden Residency route for top graduates of accredited UAE universities, including bachelor’s, master’s and doctoral graduates. Graduation alone does not establish eligibility. Which university, degree, graduation year and final GPA should I check?')
    if re.search('student|internship',q) and re.search('work permit|training permit|can i work|internship|can a student work',q) and not re.search('golden|part.time|free zone|renew|cancel',q):
        return card('MOHRE · Student training and work',STUDENT,'A MOHRE-registered employer can apply to train or employ a student aged 15 or older, subject to the permit conditions. The permit lasts three months. For training, request a no-objection certificate from your educational institution. Ask the employer to confirm the permit before you start.')
    if 'temporary work permit' in q and re.search('how long|duration|what is|approval|permission',q):
        return card('MOHRE · Temporary work permit',TEMP,'The temporary work permit lasts six months. Your current employer generally needs to approve the electronic application. MOHRE lists a specific exception for labour complaints referred to court, with cancellation conditions.')
    if re.search('renew',q) and re.search('driv|licen[cs]e',q) and re.search('valid|years|last',q) and not re.search('expired|abu dhabi|sharjah|foreign',q):
        return card('RTA · Driving licence renewal',RENEW,'A renewed Dubai driving licence is valid for one year if you are under 21. From age 21, it lasts five years for expatriate residents and ten years for UAE or GCC citizens.')
