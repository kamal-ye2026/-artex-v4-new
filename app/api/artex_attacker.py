class ArtexAssistant:
    def __init__(self, mode="read_only"):
        self.mode = mode # "read_only" أو "attack"

    def respond(self, target=None):
        if self.mode == "read_only":
            return f"أنا مجرد مراقب، أرى أن {target if target else 'المنظومة'} مستقرة حالياً."
        
        elif self.mode == "attack":
            return f"لقد حددت الهدف {target}، الآن.. اضرب!"

# التنفيذ
assistant = ArtexAssistant(mode="attack") 
print(assistant.respond(target="البنك المركزي")) 
# النتيجة: لقد حددت الهدف البنك المركزي، الآن.. اضرب!
