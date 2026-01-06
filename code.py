import sqlite3
from tkinter import *
from tkinter import ttk, messagebox, filedialog
import datetime
from tkcalendar import Calendar
import threading
from plyer import notification
import time
import csv

# -----------------------
# Database
conn = sqlite3.connect("tasks.db")
c = conn.cursor()
c.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY,
            title TEXT,
            date TEXT,
            time TEXT,
            category TEXT,
            status TEXT
)""")
conn.commit()

# -----------------------
root = Tk()
root.title("Smart To-Do List")
root.geometry("1200x700")
root.resizable(False, False)

# Elegant color palette 🌿
BG_GRADIENT_1 = "#eef2f3"
BG_GRADIENT_2 = "#8e9eab"
CARD_BG = "#ffffff"
TEXT_COLOR = "#2f2f2f"
ACCENT_COLOR = "#5e81f4"
BUTTON_HOVER = "#4763d3"

# Gradient background
gradient = Canvas(root, width=1200, height=700)
gradient.pack(fill="both", expand=True)
gradient.create_rectangle(0, 0, 1200, 700, fill=BG_GRADIENT_1, outline="")
gradient.create_rectangle(0, 0, 1200, 700, fill=BG_GRADIENT_2, outline="", stipple="gray25")

tasks = []

# -----------------------
# Tooltip
class CalendarTooltip:
    def __init__(self, widget):
        self.widget = widget
        self.tipwindow = None
    def showtip(self, text, x, y):
        self.hidetip()
        self.tipwindow = tw = Toplevel(self.widget)
        tw.wm_overrideredirect(1)
        tw.wm_geometry("+%d+%d"%(x,y))
        Label(tw, text=text, justify=LEFT, bg="#ffffe0", relief=SOLID, borderwidth=1,
              font=("Segoe UI", 9)).pack(ipadx=1)
    def hidetip(self):
        if self.tipwindow:
            self.tipwindow.destroy()
        self.tipwindow = None

tooltip = CalendarTooltip(root)

# -----------------------
# Variables
task_title_var = StringVar()
task_date_var = StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
task_time_var = StringVar(value=datetime.datetime.now().strftime("%H:%M"))
task_category_var = StringVar(value="Work")

total_var = StringVar(value="0")
pending_var = StringVar(value="0")
done_var = StringVar(value="0")
upcoming_var = StringVar(value="0")

countdown_var = StringVar(value="Select a task for countdown")
search_var = StringVar()
sort_var = StringVar(value="Date")
filter_category_var = StringVar(value="All")

# -----------------------
# Functions
def load_tasks():
    global tasks
    c.execute("SELECT * FROM tasks")
    tasks = [{"id": row[0], "title": row[1], "date": row[2], "time": row[3], "category": row[4], "status": row[5]} for row in c.fetchall()]
    update_treeview()
    highlight_calendar()

def add_task():
    title = task_title_var.get()
    date = task_date_var.get()
    time_val = task_time_var.get()
    category = task_category_var.get()
    if not title or not date or not time_val or not category:
        messagebox.showwarning("Warning", "Please fill all fields!")
        return
    try:
        datetime.datetime.strptime(date, "%Y-%m-%d")
        datetime.datetime.strptime(time_val, "%H:%M")
    except:
        messagebox.showerror("Error", "Invalid date/time format")
        return
    c.execute("INSERT INTO tasks (title, date, time, category, status) VALUES (?, ?, ?, ?, ?)",
              (title, date, time_val, category, "Pending"))
    conn.commit()
    load_tasks()
    clear_inputs()

def update_treeview():
    for item in tree.get_children():
        tree.delete(item)
    filtered = tasks
    if filter_category_var.get() != "All":
        filtered = [t for t in tasks if t["category"] == filter_category_var.get()]
    search_text = search_var.get().lower()
    if search_text:
        filtered = [t for t in filtered if search_text in t["title"].lower()]
    if sort_var.get() == "Date":
        filtered.sort(key=lambda x: (x["date"], x["time"]))
    else:
        filtered.sort(key=lambda x: x["category"])
    for task in filtered:
        tree.insert("", "end", iid=task["id"], values=(task["title"], task["date"], task["time"], task["category"], task["status"]))
    update_dashboard()

def clear_inputs():
    task_title_var.set("")
    task_date_var.set(datetime.date.today().strftime("%Y-%m-%d"))
    task_time_var.set(datetime.datetime.now().strftime("%H:%M"))
    task_category_var.set("Work")

def mark_done():
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Warning", "Select a task to mark done!")
        return
    for sel in selected:
        c.execute("UPDATE tasks SET status=? WHERE id=?", ("Done", int(sel)))
    conn.commit()
    load_tasks()

def delete_task():
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Warning", "Select a task to delete!")
        return
    for sel in selected:
        c.execute("DELETE FROM tasks WHERE id=?", (int(sel),))
    conn.commit()
    load_tasks()

def highlight_calendar():
    cal.calevent_remove("all")
    date_dict = {}
    for t in tasks:
        date_dict.setdefault(t["date"], []).append(t)
    for date_str, task_list in date_dict.items():
        try:
            date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            for task in task_list:
                cal.calevent_create(date_obj, task["title"], task["category"])
        except:
            pass
    # Elegant but colorful
    cal.tag_config("Work", background="#91baff", foreground="black")
    cal.tag_config("Study", background="#f9de8a", foreground="black")
    cal.tag_config("Personal", background="#a8ebc2", foreground="black")
    cal.tag_config("Other", background="#f8b8b8", foreground="black")

def select_date(event):
    task_date_var.set(cal.get_date())

def show_tooltip(event):
    date_str = cal.get_date()
    date_tasks = [t for t in tasks if t["date"] == date_str]
    if date_tasks:
        text = "\n".join([f"{t['time']} - {t['title']} ({t['category']})" for t in date_tasks])
        tooltip.showtip(text, event.x_root+10, event.y_root+10)
    else:
        tooltip.hidetip()

def hide_tooltip(event):
    tooltip.hidetip()

def start_countdown():
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Warning", "Select a task for countdown")
        return
    task = next(t for t in tasks if t["id"] == int(selected[0]))
    target = datetime.datetime.strptime(task["date"] + " " + task["time"], "%Y-%m-%d %H:%M")

    def run():
        while True:
            now = datetime.datetime.now()
            diff = target - now
            if diff.total_seconds() <= 0:
                countdown_var.set("Time's up!")
                notification.notify(title="Task Reminder", message=f"{task['title']} is due now!", timeout=10)
                break
            countdown_var.set(str(diff).split(".")[0])
            time.sleep(1)
    threading.Thread(target=run, daemon=True).start()

def update_dashboard():
    total_var.set(len(tasks))
    pending_var.set(len([t for t in tasks if t["status"] == "Pending"]))
    done_var.set(len([t for t in tasks if t["status"] == "Done"]))
    upcoming_var.set(len([t for t in tasks if t["status"] == "Pending" and datetime.datetime.strptime(
        t["date"] + " " + t["time"], "%Y-%m-%d %H:%M") > datetime.datetime.now()]))

def export_csv():
    file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
    if not file_path:
        return
    with open(file_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Title", "Date", "Time", "Category", "Status"])
        for t in tasks:
            writer.writerow([t["title"], t["date"], t["time"], t["category"], t["status"]])
    messagebox.showinfo("Export", "Tasks exported successfully!")

# -----------------------
# Elegant Layout
style = ttk.Style()
style.theme_use("clam")

left_frame = Frame(root, bg=CARD_BG, bd=0, highlightthickness=0)
left_frame.place(x=20, y=40, width=350, height=600)

Label(left_frame, text="📅 Task Calendar", font=("Segoe UI", 14, "bold"), bg=CARD_BG, fg=TEXT_COLOR).pack(pady=10)
cal = Calendar(left_frame, selectmode="day", date_pattern="yyyy-mm-dd", font=("Segoe UI", 12))
cal.pack(pady=10)
cal.bind("<<CalendarSelected>>", select_date)
cal.bind("<Motion>", show_tooltip)
cal.bind("<Leave>", hide_tooltip)

# Right section
right_frame = Frame(root, bg=CARD_BG, bd=0, highlightthickness=0)
right_frame.place(x=400, y=40, width=780, height=600)

Label(right_frame, text="Smart To-Do List", font=("Segoe UI", 18, "bold"), bg=CARD_BG, fg=ACCENT_COLOR).pack(pady=10)

# Input
input_frame = Frame(right_frame, bg=CARD_BG)
input_frame.pack(fill=X, padx=10)
Label(input_frame, text="Title:", bg=CARD_BG, fg=TEXT_COLOR).grid(row=0, column=0, padx=5, pady=5)
Entry(input_frame, textvariable=task_title_var).grid(row=0, column=1, padx=5)
Label(input_frame, text="Date:", bg=CARD_BG, fg=TEXT_COLOR).grid(row=0, column=2, padx=5)
Entry(input_frame, textvariable=task_date_var).grid(row=0, column=3, padx=5)
Label(input_frame, text="Time:", bg=CARD_BG, fg=TEXT_COLOR).grid(row=1, column=0, padx=5)
Entry(input_frame, textvariable=task_time_var).grid(row=1, column=1, padx=5)
Label(input_frame, text="Category:", bg=CARD_BG, fg=TEXT_COLOR).grid(row=1, column=2, padx=5)
ttk.Combobox(input_frame, textvariable=task_category_var, values=["Work", "Study", "Personal", "Other"], state="readonly").grid(row=1, column=3, padx=5)

btn = Button(input_frame, text="Add Task", command=add_task, bg=ACCENT_COLOR, fg="white", font=("Segoe UI", 10, "bold"), relief=FLAT)
btn.grid(row=2, column=0, columnspan=4, pady=10)

def on_enter(e): e.widget.config(bg=BUTTON_HOVER)
def on_leave(e): e.widget.config(bg=ACCENT_COLOR)
btn.bind("<Enter>", on_enter)
btn.bind("<Leave>", on_leave)

# Treeview
tree_frame = Frame(right_frame, bg=CARD_BG)
tree_frame.pack(fill=BOTH, expand=True, padx=10, pady=10)
columns = ("Title", "Date", "Time", "Category", "Status")
tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10)
for col in columns:
    tree.heading(col, text=col)
    tree.column(col, width=120)
tree.pack(fill=BOTH, expand=True)

# Buttons
btn_frame = Frame(right_frame, bg=CARD_BG)
btn_frame.pack(pady=5)
Button(btn_frame, text="Mark Done", command=mark_done, bg="#5cb85c", fg="white", width=15).pack(side=LEFT, padx=5)
Button(btn_frame, text="Delete Task", command=delete_task, bg="#d9534f", fg="white", width=15).pack(side=LEFT, padx=5)
Button(btn_frame, text="Countdown", command=start_countdown, bg="#f0ad4e", fg="black", width=15).pack(side=LEFT, padx=5)
Button(btn_frame, text="Export CSV", command=export_csv, bg="#9370DB", fg="white", width=15).pack(side=LEFT, padx=5)

Label(right_frame, textvariable=countdown_var, font=("Segoe UI", 12, "bold"), bg=CARD_BG, fg="green").pack(pady=5)

# Dashboard
dash = Frame(right_frame, bg="#f7f9fc", bd=1, relief=GROOVE)
dash.pack(fill=X, padx=10, pady=10)
Label(dash, text="Total:", bg="#f7f9fc").grid(row=0, column=0, padx=5, pady=5)
Label(dash, textvariable=total_var, bg="#f7f9fc").grid(row=0, column=1)
Label(dash, text="Pending:", bg="#f7f9fc").grid(row=0, column=2)
Label(dash, textvariable=pending_var, bg="#f7f9fc").grid(row=0, column=3)
Label(dash, text="Done:", bg="#f7f9fc").grid(row=0, column=4)
Label(dash, textvariable=done_var, bg="#f7f9fc").grid(row=0, column=5)
Label(dash, text="Upcoming:", bg="#f7f9fc").grid(row=0, column=6)
Label(dash, textvariable=upcoming_var, bg="#f7f9fc").grid(row=0, column=7)

# -----------------------
# Background Notifications
notified_tasks = set()
def background_notifications():
    while True:
        now = datetime.datetime.now().replace(second=0, microsecond=0)
        for t in tasks:
            if t["status"] == "Pending":
                task_time = datetime.datetime.strptime(t["date"] + " " + t["time"], "%Y-%m-%d %H:%M")
                if task_time <= now and t["id"] not in notified_tasks:
                    notification.notify(
                        title="Task Reminder ⏰",
                        message=f"'{t['title']}' from {t['category']} is due now!",
                        timeout=10
                    )
                    notified_tasks.add(t["id"])
        time.sleep(60)

threading.Thread(target=background_notifications, daemon=True).start()
load_tasks()
root.mainloop()