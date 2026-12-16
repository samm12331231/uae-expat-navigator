"""Arabic catalogue metadata for the English source PDFs."""
import re

TITLES = {
    'permit_student':'إقامة الطالب الجامعي كفالة الجامعة للطلاب',
    'permit_family':'إقامة أفراد الأسرة كفالة الزوجة والأطفال',
    'permit_owner':'إقامة مالك العقار بدون كفيل',
    'permit_private_sector':'إقامة موظف القطاع الخاص',
    'virtual_work_residence':'إقامة العمل عن بعد الراتب',
    'visa_status_change':'تعديل الوضع داخل الدولة تغيير التأشيرة',
    'work_permit_overseas':'تصريح استقدام عامل من خارج الدولة',
    'work_permit_mission':'تصريح عمل مهمة',
    'work_permit_golden_visa':'تصريح عمل لحاملي الإقامة الذهبية',
    'service_details':'استبدال رخصة قيادة أجنبية دبي'
}

def metadata(name,page,body):
    title=next((v for k,v in TITLES.items() if name.endswith(k)), '')
    if 'renewal' in name:
        title='تجديد الإقامة'
    if 'Permit Duration' in body:
        title+=' مدة التصريح'
    if 'Required Documents' in body or 'Requirements 1.' in body:
        title+=' المستندات المطلوبة الأوراق'
    if 'Fees' in body:
        title+=' الرسوم'
    return title
