# ARTEX AI: Powerful Export
# تحويل التسلسل: بيانات خام -> إحصائيات -> قرار نهائي

def generate_export(raw_data):
    # المرحلة 1: البيانات الخام (Raw Data)
    stats = sum(raw_data) / len(raw_data) 
    
    # المرحلة 2: الإحصائيات (Statistics)
    intelligence = f"Average Performance: {stats}"
    
    # المرحلة 3: القرار النهائي (Final Decision)
    decision = "KEEP" if stats > 0.5 else "DISCARD"
    
    return {
        "stats": intelligence,
        "decision": decision
    }

# مثال: تحويل قائمة حضور الموظفين إلى قرار (بقاء أو رحيل)
# final_report = generate_export([1, 0, 1, 1])
