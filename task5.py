import sqlite3

from flask import Flask, request

app = Flask(__name__)
DB_FILE = "todo.db"



def init_db():
    """创建 tasks 表，如果不存在就建一个"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS tasks
                   (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       title TEXT NOT NULL,
                       completed INTEGER DEFAULT 0
                   )
                """)
    conn.commit()
    conn.close()



@app.route('/tasks', methods=['POST'])
def create_task():
    data = request.get_json()

    title = data.get('title', '')


    if title == '':
        return Flask({'error': '标题不能为空'}), 400


    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO tasks (title, completed) VALUES (?, 0)", (title,))
    conn.commit()


    task_id = cursor.lastrowid
    conn.close()


    return Flask({
        'id': task_id,
        'title': title,
        'completed': False
    }), 201



@app.route('/tasks', methods=['GET'])
def get_tasks():
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)

    keyword = request.args.get('keyword', '')
    completed = request.args.get('completed', '')


    if page < 1:
        page = 1

    if limit < 1:
        limit = 1
    elif limit > 100:
        limit = 100


    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()


    sql_count = "SELECT COUNT(*) FROM tasks"
    conditions = []  # 放 WHERE 条件
    params = []  # 放参数（防注入）


    if keyword != '':
        conditions.append("title LIKE ?")
        params.append('%' + keyword + '%')


    if completed == 'true' or completed == '1':
        conditions.append("completed = 1")
    elif completed == 'false' or completed == '0':
        conditions.append("completed = 0")


    if len(conditions) > 0:
        sql_count += " WHERE " + " AND ".join(conditions)


    cursor.execute(sql_count, params)
    total = cursor.fetchone()[0]


    sql_data = "SELECT id, title, completed FROM tasks"
    if len(conditions) > 0:
        sql_data += " WHERE " + " AND ".join(conditions)


    offset = (page - 1) * limit
    sql_data += " ORDER BY id ASC LIMIT ? OFFSET ?"


    params.append(limit)
    params.append(offset)

    cursor.execute(sql_data, params)
    rows = cursor.fetchall()
    conn.close()


    tasks = []
    for row in rows:
        tasks.append({
            'id': row[0],
            'title': row[1],
            'completed': (row[2] == 1)
        })


    if total == 0:
        total_pages = 0
    else:
        total_pages = (total + limit - 1) // limit  # 向上取整


    return Flask({
        'tasks': tasks,
        'total': total,
        'page': page,
        'limit': limit,
        'total_pages': total_pages
    }), 200



@app.route('/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("SELECT id, title, completed FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    conn.close()


    if row is None:
        return Flask({'error': '任务不存在'}), 404


    return Flask({
        'id': row[0],
        'title': row[1],
        'completed': (row[2] == 1)
    }), 200



@app.route('/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    data = request.get_json()
    title = data.get('title', '')
    completed = data.get('completed', None)


    if title == '':
        return Flask({'error': '标题不能为空'}), 400

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()


    cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    if row is None:
        conn.close()
        return Flask({'error': '任务不存在'}), 404


    if completed is not None:
        comp_val = 1 if completed else 0
        cursor.execute(
            "UPDATE tasks SET title = ?, completed = ? WHERE id = ?",
            (title, comp_val, task_id)
        )
    else:

        cursor.execute("UPDATE tasks SET title = ? WHERE id = ?", (title, task_id))

    conn.commit()
    conn.close()

    return Flask({'message': '修改成功'}), 200



@app.route('/tasks/<int:task_id>/complete', methods=['PUT'])
def complete_task(task_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()


    cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    if row is None:
        conn.close()
        return Flask({'error': '任务不存在'}), 404


    cursor.execute("UPDATE tasks SET completed = 1 WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()

    return Flask({'message': '任务已完成'}), 200



@app.route('/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()


    cursor.execute("SELECT id FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    if row is None:
        conn.close()
        return Flask({'error': '任务不存在'}), 404


    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()

    return Flask({'message': '删除成功'}), 200



if __name__ == '__main__':
    init_db()  # 启动前先建好表
    app.run(debug=True, port=5000)
