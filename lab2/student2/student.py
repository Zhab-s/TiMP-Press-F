replase_set = [
    ("http", " http"),
    ("http://", "https://"),
    ("Https://", "https://"),
    ("https:/vk", "https://vk"),
    ("hhtps://", "https://"),
    ("https:vk", "https://vk"),
    ("httpc://", "https://"),
    ("https//", "https://"),
    ("https://vk. com/", "https://vk.ru/"),
    ("%3A", ":"),
    ("%2D", "-"),
]
replase_url_set = [
    ("fast.vk.com", "vk.ru"),
    ("m.ok.ru", "ok.ru"),
    ("m.vk.com", "vk.ru"),
    ("m.vk.ru", "vk.ru"),
    ("vk.com", "vk.ru"),
    ("vk/com", "vk.ru"),
]

def solve(line):
    # 1. Применяем первый пакет замен ко всей строке
    for repl in replase_set:
        line = line.replace(*repl)
    # 2. Восстанавливаем протокол, если ссылка начинается прямо с домена
    if line.startswith("t.me/"):
        line = "https://" + line
    if line.startswith("vk.com"):
        line = "https://" + line
    if line.startswith("ttps"):
        line = "h" + line
    res = list()
    # 3. Разделяем строку (благодаря добавлению пробела к 'http' склеенные ссылки тоже разделятся)
    for url in line.split():
        # 4. Применяем замены доменов ко всем частям URL
        for repl in replase_url_set:
            url = url.replace(*repl)
        # 5. Очистка от знаков препинания по краям
        url = url.strip(",")
        url = url.strip(";")
        # 6. Обработка якоря для ВКонтакте
        if "vk.ru" in url:
            url = url.replace("#", "?")
        # 7. Игнорируем куски текста, которые не являются ссылками (или вложенные хвосты без https://)
        if "https://" not in url:
            continue
        # 8. Отсекаем параметры запроса
        url0 = url.split("?")[0]
        # 9. Игнорируем ссылку, если остался только голый домен ВКонтакте
        if url0 == "https://vk.ru":
            continue
        res.append(url0)
    return res