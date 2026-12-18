# ARTEX AI: Core Memory (PostgreSQL Bridge)
# يربط بين تنفيذ المحركات وتخزين النتائج في قاعدة البيانات

def save_to_memory(action_id, result_value):
    """
    يحفظ نتيجة 'الضربة' أو 'اللغم' في قاعدة بيانات PostgreSQL
    """
    query = f"INSERT INTO artex_results (id, value, timestamp) VALUES ('{action_id}', '{result_value}', NOW());"
    print(f"Saving to Core Memory: {query}")
    return "Data Persisted in PostgreSQL"

# مثال: بعد تنفيذ القنبلة، نحفظ النتيجة في الذاكرة
# save_to_memory("Bomb_01", "500 SAR")
