from sscws.sscws import SscWs

ssc = SscWs()

def scan_nasa_ids():
    print("📡 Подключаюсь к базе NASA SSCWeb...")
    try:
        all_satellites = ssc.get_observatories()
        
        # Если пришло всего 2 объекта (как на твоем скрине) — это странно, 
        # проверим, что это за ребята.
        print(f"✅ Объектов в списке: {len(all_satellites)}")
        print("-" * 30)

        keywords = ['orion', 'artemis', 'iss', 'explor']
        
        for sat in all_satellites:
            # Обрабатываем и строку, и словарь
            sid = sat.lower() if isinstance(sat, str) else str(sat.get('Id', '')).lower()
            
            if any(key in sid for key in keywords):
                print(f"Найден подходящий ID: {sid}")
        
        # Если ничего не нашли, выведем вообще всё, что есть
        if len(all_satellites) < 10:
            print("Весь список доступных ID:", all_satellites)

    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    scan_nasa_ids()