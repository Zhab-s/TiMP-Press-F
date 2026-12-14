replase_set = [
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
    for repl in replase_set:
        line = line.replace(*repl)
    if line.startswith("t.me/"):
        line = "https://" + line
    if line.startswith("vk.com"):
        line = "https://" + line
    if line.startswith("ttps"):
        line = "h" + line
    res = list()
    for url in line.split():
        for repl in replase_url_set:
            url = url.replace(*repl)
        url = url.strip(",")
        url = url.strip(";")
        if "vk.ru" in url:
            url = url.replace("#", "?")
        if "https://" not in url:
            continue
        url0 = url.split("?")[0]
        if url0 == "https://vk.ru":
            continue
        res.append(url0)
    return res