# ARTEX AI: Dashboard View
# تحويل البيانات من PostgreSQL إلى عرض بصري (App & Admin)

def render_dashboard(role="admin"):
    if role == "admin":
        return "Admin View: Global Statistics & Strategic Decisions"
    else:
        return "App View: Daily Tasks & Operational Signals"

# مثال: المدير يرى الصورة الكبيرة، الموظف يرى مهمته اليومية
# view = render_dashboard("admin")
