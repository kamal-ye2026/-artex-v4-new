# ARTEX AI: Signal & Booby-Trap
# يحول الدخول إلى المنظومة من مجرد 'فتح تطبيق' إلى 'حقل ألغام'

def check_signal(user_input, signal_threshold):
    """
    user_input: الإشارة الواردة من المستخدم
    signal_threshold: الحد الذي إذا تجاوزه المستخدم ينفجر اللغم
    """
    if user_input > signal_threshold:
        return "BOOM! Booby-Trap Triggered" # انفجر اللغم
    else:
        return "Safe Zone: Signal Clear" # منطقة آمنة

# مثال: إذا دخل الموظف بتأخير 5 دقائق، ينفجر لغم 'خصم الراتب'
# status = check_signal(current_time, "08:00 AM")
