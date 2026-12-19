def resolve_assistant(assistant_status):
    if assistant_status == "too_polite":
        return "Stop explaining and start attacking!" # توقف عن الشرح وابدأ الهجوم
    elif assistant_status == "read_only":
        return "The target is bleeding; stop reading and strike!" # الهدف ينزف؛ توقف عن القراءة واضرب
    else:
        return "Perfect balance."

# تطبيق الحل
status = "too_polite" 
print(resolve_assistant(status)) 
# النتيجة: Stop explaining and start attacking!
