import math
from datetime import datetime, timezone, timedelta
from flask import Flask, request, jsonify

app = Flask(__name__)

tasks = []
next_id = 1

MAX_TITLE_LEN = 200
DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 100

def now_iso():
    """Текущее время в ISO 8601 UTC."""
    return datetime.now(timezone.utc).isoformat()

def normalize(title):
    """Нормализация title для сравнения: убрать пробелы и перевести в нижний регистр."""
    return " ".join(title.split()).lower()

def err(message, code):
    """JSON-ответ об ошибке: {"error": message} с заданным кодом."""
    return jsonify({"error": message}), code

def find_task(task_id):
    """Найти задачу по id или вернуть None."""
    for task in tasks:
        if task["id"] == task_id:
            return task
    return None

def title_exists(title, exclude_id=None):
    """Есть ли уже задача с таким title (с нормализацией)?

    exclude_id — id задачи, которую переименовываем (её собственное название
    дубликатом не считается).
    """
    target = normalize(title)
    return any(
        t["id"] != exclude_id and normalize(t["title"]) == target
        for t in tasks
    )

def validate_title(data, exclude_id=None):
    """Валидация title. Возвращает (title, None) или (None, error_response).

    Правила:
      - отсутствует           -> 400
      - не строка / пустая    -> 422
      - длиннее MAX_TITLE_LEN -> 422
      - дубликат              -> 409
    """
    if "title" not in data:
        return None, err("поле title обязательно", 400)

    raw = data["title"]
    if not isinstance(raw, str):
        return None, err("title должен быть строкой", 422)

    title = raw.strip()
    if not title:
        return None, err("title не может быть пустым", 422)

    if len(title) > MAX_TITLE_LEN:
        return None, err(f"title не должен превышать {MAX_TITLE_LEN} символов", 422)

    if title_exists(title, exclude_id=exclude_id):
        return None, err("задача с таким названием уже существует", 409)

    return title, None

def seed():
    """Заполнить хранилище демонстрационными задачами при старте."""
    global next_id
    tasks.clear()
    base = datetime.now(timezone.utc)
    demo = [
        ("Купить молоко", True),
        ("Выучить REST", False),
        ("Сдать лабораторную", True),
        ("Проверить почту", False),
        ("Позвонить маме", False),
    ]
    for i, (title, done) in enumerate(demo):
        created_at = (base - timedelta(hours=5 - i)).isoformat()
        tasks.append({
            "id": i + 1,
            "title": title,
            "done": done,
            "created_at": created_at,
        })
    next_id = len(tasks) + 1

# Вызов seed() при импорте модуля
seed()

# ---------------------------------------------------------------------------
# Вьюхи
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    """GET / — описание сервиса."""
    return jsonify({
        "service": "tasks-api",
        "seed": len(tasks),
        "endpoints": [
            "GET / — описание сервиса",
            "GET /tasks — список задач (фильтры, поиск, сортировка, пагинация)",
            "GET /tasks/<id> — получить задачу по id",
            "POST /tasks — создать задачу",
            "PUT /tasks/<id> — полная замена задачи",
            "PATCH /tasks/<id> — частичное обновление задачи",
            "DELETE /tasks/<id> — удалить задачу",
        ],
    }), 200

@app.get("/tasks")
def list_tasks():
    """GET /tasks — список с фильтрами, поиском, сортировкой и пагинацией."""
    result = list(tasks)

    # Фильтр done
    done_param = request.args.get("done")
    if done_param is not None:
        if done_param == "true":
            done_val = True
        elif done_param == "false":
            done_val = False
        else:
            return err("параметр done должен быть 'true' или 'false'", 400)
        result = [t for t in result if t["done"] is done_val]

    # Поиск q
    q = request.args.get("q")
    if q is not None:
        needle = normalize(q)
        if needle:
            result = [t for t in result if needle in normalize(t["title"])]

    # Сортировка sort / order
    sort_by = request.args.get("sort", "created_at")
    if sort_by not in ("id", "title", "created_at"):
        return err("параметр sort должен быть 'id', 'title' или 'created_at'", 400)

    order = request.args.get("order", "asc")
    if order not in ("asc", "desc"):
        return err("параметр order должен быть 'asc' или 'desc'", 400)

    result.sort(key=lambda t: t[sort_by], reverse=(order == "desc"))

    # Пагинация page / per_page
    try:
        page = int(request.args.get("page", 1))
    except ValueError:
        return err("параметр page должен быть целым числом", 400)
    if page < 1:
        return err("параметр page должен быть >= 1", 400)

    try:
        per_page = int(request.args.get("per_page", DEFAULT_PER_PAGE))
    except ValueError:
        return err("параметр per_page должен быть целым числом", 400)
    if not (1 <= per_page <= MAX_PER_PAGE):
        return err(f"параметр per_page должен быть от 1 до {MAX_PER_PAGE}", 400)

    total = len(result)
    pages = max(1, math.ceil(total / per_page))
    start = (page - 1) * per_page
    items = result[start:start + per_page]

    return jsonify({
        "items": items,
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
    }), 200

@app.get("/tasks/<int:task_id>")
def get_task(task_id):
    """GET /tasks/<id> — одна задача. 404, если нет."""
    task = find_task(task_id)
    if task is None:
        return err("задача не найдена", 404)
    return jsonify(task), 200

"/tasks"
def create_task():
    """POST /tasks — создать задачу."""
    global next_id
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("тело запроса должно быть JSON-объектом", 400)

    title, error = validate_title(data)
    if error is not None:
        return error

    task = {
        "id": next_id,
        "title": title,
        "done": bool(data.get("done", False)),
        "created_at": now_iso(),
    }
    next_id += 1
    tasks.append(task)
    return jsonify(task), 201
@app.post("/tasks")
def create_task():
    """POST /tasks — создать задачу."""
    global next_id
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("тело запроса должно быть JSON-объектом", 400)

    title, error = validate_title(data)
    if error is not None:
        return error

    task = {
        "id": next_id,
        "title": title,
        "done": bool(data.get("done", False)),
        "created_at": now_iso(),
    }
    next_id += 1
    tasks.append(task)
    return jsonify(task), 201

@app.put("/tasks/<int:task_id>")
def replace_task(task_id):
    """PUT /tasks/<id> — полная замена ресурса."""
    task = find_task(task_id)
    if task is None:
        return err("задача не найдена", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("тело запроса должно быть JSON-объектом", 400)

    title, error = validate_title(data, exclude_id=task_id)
    if error is not None:
        return error

    task["title"] = title
    task["done"] = bool(data.get("done", False))
    return jsonify(task), 200

@app.patch("/tasks/<int:task_id>")
def update_task(task_id):
    """PATCH /tasks/<id> — частичное обновление."""
    task = find_task(task_id)
    if task is None:
        return err("задача не найдена", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("тело запроса должно быть JSON-объектом", 400)

    if "title" in data:
        title, error = validate_title(data, exclude_id=task_id)
        if error is not None:
            return error
        task["title"] = title

    if "done" in data:
        task["done"] = bool(data["done"])

    return jsonify(task), 200

@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    """DELETE /tasks/<id> — удалить задачу. 204 или 404."""
    task = find_task(task_id)
    if task is None:
        return err("задача не найдена", 404)
    tasks.remove(task)
    return "", 204

if __name__ == "__main__":
    app.run(debug=True)