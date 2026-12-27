import time
from tkinter import Tk,Label,Entry,Button,messagebox

window = Tk()
window.title("简易的计时器")
window.geometry("300x300")

time_label = Label(window,text="00:00",font=("Arial",30))
time_label.pack(pady=20)

def format_time(total_seconds):
    mins = total_seconds // 60
    secs = total_seconds % 60
    return f"{mins:02d}:{secs:02d}"

def start_timer():
    try:
        minutes = int(Entry.get())
    except:
        messagebox.showerror("错误","请输入有效数字(分钟数)")
        return

    total_seconds = minutes * 60

    while total_seconds >= 0:
        current_time = format_time(total_seconds)
        time_label.config(text=current_time,font=("Arial",30))
        window.update()
        time.sleep(1)
        total_seconds -= 1

    messagebox.showinfo("提示","时间到了！")

def reset_timer():
    time_label.config(text="00:00",font=("Arial",30))
    Entry.delete(0,"end")

Entry = Entry(window,font=("Arial",16),width=20,bg="#ffefef")
Entry.pack(pady=5)

start_button = Button(window,text="开始倒计时",font=("Arial",14),command=start_timer)
start_button.pack(pady=10)

reset_button = Button(window,text=("重置时间"),font=("Arial",14),command=reset_timer)
reset_button.pack(pady=10)

window.mainloop()
