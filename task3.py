import json
import os

DATA_FILE = "task.json"

def load_tasks():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=4)

def add_tasks(tasks):
    title = input("请输入任务:").strip()
    if title:
        task_id = max([t['id'] for t in tasks],default=0) + 1
        tasks.append({"id":task_id,"title": title,"completed": False})
        save_tasks(tasks)
        print(f"任务[{task_id}]添加成功")
    else:
        print("任务内容不能为空")

def view_tasks(tasks):
    print("任务列表：")
    for t in tasks:
        status = "[此任务已经完成了]" if t['completed'] else "[ ]代办"
        print(f"ID:{t['id']} | {status} | {t['title']}")

def complete_tasks(tasks):
    view_tasks(tasks)
    if tasks:
        try:
            task_id = int(input("请输入想要完成的任务的ID:"))
            for t in tasks:
                if task_id == t['id']:
                    t["completed"] = True
                    save_tasks(tasks)
                    print("该任务已标记完成")
                    return
            print(f"未找到ID为{task_id}的任务")
        except ValueError:
            print("输入无效，请输入正确的数字ID。")

def delete_tasks(tasks):
    view_tasks(tasks)
    if tasks:
        try:
            task_id = int(input("请输入想要删除的任务ID："))
            task_to_remove = next((t for t in tasks if t['id'] == task_id), None)
            if task_to_remove:
                tasks.remove(task_to_remove)
                save_tasks(tasks)
                print("该任务已经删除成功")
            else:
                print(f"未找到有效的ID为{task_id}的任务。")
        except ValueError:
            print("输入无效，请输入有效数字ID")

def main():
    tasks = load_tasks()
    while True:
        print("欢迎使用任务管理器")
        print("1.添加任务")
        print("2.查看任务")
        print("3.完成任务")
        print("4.删除任务")
        print("5.退出程序")

        choice = input("请选择（1-5）:").strip()
        if choice == "1":
            add_tasks(tasks)
        elif choice == "2":
            view_tasks(tasks)
        elif choice == "3":
            complete_tasks(tasks)
        elif choice == "4":
            delete_tasks(tasks)
        elif choice == "5":
            print("再见！")
            break
        else:
            print("无效的选择，请重新输入。")

if __name__ == "__main__":
    main()
