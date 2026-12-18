import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import random
from datetime import datetime, date

FIELDS = [
    "Application No", "Student Name", "Date of Birth",
    "Age", "Gender", "Aadhaar Last 4"
]

students = []
selected_students = []
waiting_list = []
lottery_done = False


def calculate_age(dob_text):
    """Calculate age from a date written as DD-MM-YYYY."""
    birth_date = datetime.strptime(dob_text, "%d-%m-%Y").date()
    today = date.today()
    if birth_date > today:
        raise ValueError("Date of birth cannot be in the future.")
    age = today.year - birth_date.year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age


def clear_form():
    app_entry.delete(0, tk.END)
    name_entry.delete(0, tk.END)
    dob_entry.delete(0, tk.END)
    gender_combo.set("")
    aadhaar_entry.delete(0, tk.END)
    age_var.set("")


def update_age(event=None):
    dob = dob_entry.get().strip()
    if not dob:
        age_var.set("")
        return
    try:
        age_var.set(str(calculate_age(dob)))
    except ValueError:
        age_var.set("")


def refresh_table(records=None):
    """Show supplied records, or all applicants by default."""
    student_table.delete(*student_table.get_children())
    for student in (students if records is None else records):
        student_table.insert("", "end", values=tuple(student[f] for f in FIELDS))
    status_var.set(
        f"Total applicants: {len(students)}"
        + (f" | Showing: {len(students if records is None else records)}" )
    )


def invalidate_previous_lottery():
    """A changed applicant list means the old lottery result is no longer current."""
    global selected_students, waiting_list, lottery_done
    selected_students = []
    waiting_list = []
    lottery_done = False


def add_student():
    app_no = app_entry.get().strip()
    name = name_entry.get().strip()
    dob = dob_entry.get().strip()
    gender = gender_combo.get().strip()
    aadhaar = aadhaar_entry.get().strip()

    if not all([app_no, name, dob, gender]):
        messagebox.showwarning("Missing details", "Enter application number, name, DOB and gender.")
        return
    if any(s["Application No"] == app_no for s in students):
        messagebox.showerror("Duplicate", "That application number already exists.")
        return
    if aadhaar and (len(aadhaar) != 4 or not aadhaar.isdigit()):
        messagebox.showerror("Invalid entry", "Enter only the last 4 Aadhaar digits, or leave blank.")
        return
    try:
        age = calculate_age(dob)
    except ValueError:
        messagebox.showerror("Invalid DOB", "Use DD-MM-YYYY, for example 15-06-2019. DOB cannot be in the future.")
        return

    student = {
        "Application No": app_no,
        "Student Name": name,
        "Date of Birth": dob,
        "Age": age,
        "Gender": gender,
        "Aadhaar Last 4": aadhaar
    }
    students.append(student)
    invalidate_previous_lottery()
    refresh_table()
    clear_form()
    messagebox.showinfo("Saved", "Student added successfully.")


def import_students():
    path = filedialog.askopenfilename(
        title="Choose applicant CSV",
        filetypes=[("CSV files", "*.csv")]
    )
    if not path:
        return

    added = 0
    skipped = 0
    existing = {s["Application No"] for s in students}
    try:
        with open(path, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            required = {"Application No", "Student Name", "Date of Birth", "Gender"}
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                messagebox.showerror(
                    "CSV format error",
                    "Required headings: Application No, Student Name, Date of Birth, Gender. "
                    "Optional heading: Aadhaar Last 4."
                )
                return

            for row in reader:
                try:
                    app_no = (row.get("Application No") or "").strip()
                    name = (row.get("Student Name") or "").strip()
                    dob = (row.get("Date of Birth") or "").strip()
                    gender = (row.get("Gender") or "").strip()
                    aadhaar = (row.get("Aadhaar Last 4") or "").strip()
                    if not app_no or not name or not dob or gender not in ("Male", "Female", "Other"):
                        skipped += 1
                        continue
                    if app_no in existing:
                        skipped += 1
                        continue
                    if aadhaar and (len(aadhaar) != 4 or not aadhaar.isdigit()):
                        skipped += 1
                        continue
                    age = calculate_age(dob)
                    students.append({
                        "Application No": app_no,
                        "Student Name": name,
                        "Date of Birth": dob,
                        "Age": age,
                        "Gender": gender,
                        "Aadhaar Last 4": aadhaar
                    })
                    existing.add(app_no)
                    added += 1
                except (ValueError, TypeError):
                    skipped += 1
    except (OSError, csv.Error, UnicodeError) as error:
        messagebox.showerror("Import error", str(error))
        return

    if added:
        invalidate_previous_lottery()
    refresh_table()
    messagebox.showinfo("Import finished", f"Added: {added}\nSkipped: {skipped}")


def show_all_students():
    refresh_table()


def select_lottery():
    global selected_students, waiting_list, lottery_done

    if len(students) < 50:
        messagebox.showwarning("Not enough applicants", "At least 50 valid applicants are required.")
        return

    if not messagebox.askyesno(
        "Confirm lottery",
        f"Conduct a new lottery for 50 places from {len(students)} applicants?"
    ):
        return

    selected_students = random.SystemRandom().sample(students, 50)
    winner_numbers = {s["Application No"] for s in selected_students}
    waiting_list = [s for s in students if s["Application No"] not in winner_numbers]
    lottery_done = True
    refresh_table(selected_students)
    status_var.set(f"Lottery complete | Selected: 50 | Waiting list: {len(waiting_list)}")
    show_winners_window()


def show_winners_window():
    """Open a separate window and reveal winners with a simple visual count-up."""
    if not lottery_done:
        return

    win = tk.Toplevel(root)
    win.title("Balvatika Lottery - Selected Students")
    win.geometry("900x600")
    win.configure(bg="#F3F7FB")

    tk.Label(
        win, text="CONGRATULATIONS!",
        font=("Arial", 24, "bold"), bg="#154360", fg="white", pady=14
    ).pack(fill="x")
    tk.Label(
        win, text="BALVATIKA LOTTERY RESULT",
        font=("Arial", 16, "bold"), bg="#F3F7FB", fg="#154360"
    ).pack(pady=(14, 4))

    counter_var = tk.StringVar(value="Preparing the result...")
    tk.Label(win, textvariable=counter_var, font=("Arial", 13, "bold"),
             bg="#F3F7FB", fg="#117864").pack(pady=5)

    result_frame = tk.Frame(win, bg="white")
    result_frame.pack(fill="both", expand=True, padx=20, pady=12)

    result_table = ttk.Treeview(result_frame, columns=FIELDS, show="headings", height=15)
    for field in FIELDS:
        result_table.heading(field, text=field)
        result_table.column(field, width=125, anchor="center")
    result_table.column("Student Name", width=175)
    result_table.pack(fill="both", expand=True, side="left")

    scroll = ttk.Scrollbar(result_frame, orient="vertical", command=result_table.yview)
    result_table.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")

    reveal_order = selected_students[:]

    def reveal(index=0):
        if index < len(reveal_order):
            student = reveal_order[index]
            result_table.insert("", "end", values=tuple(student[f] for f in FIELDS))
            counter_var.set(f"Selected students revealed: {index + 1} / 50")
            win.after(70, lambda: reveal(index + 1))
        else:
            counter_var.set("Lottery complete: 50 students selected.")

    reveal()

    tk.Button(
        win, text="CLOSE", command=win.destroy,
        bg="#154360", fg="white", font=("Arial", 10, "bold"), width=16, pady=7
    ).pack(pady=10)


def save_records(records, default_name, title):
    if not records:
        messagebox.showwarning("No result", "There are no records to save yet.")
        return
    path = filedialog.asksaveasfilename(
        title=title, defaultextension=".csv", initialfile=default_name,
        filetypes=[("CSV files", "*.csv")]
    )
    if not path:
        return
    try:
        with open(path, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(records)
        messagebox.showinfo("Saved", f"File saved successfully:\n{path}")
    except OSError as error:
        messagebox.showerror("Save error", str(error))


def save_selected():
    if not lottery_done:
        messagebox.showwarning("No lottery result", "Conduct the lottery first.")
        return
    save_records(selected_students, "Selected_Students.csv", "Save selected students")


def save_waiting():
    if not lottery_done:
        messagebox.showwarning("No lottery result", "Conduct the lottery first.")
        return
    save_records(waiting_list, "Waiting_List.csv", "Save waiting list")


# ---------------- MAIN WINDOW ----------------

root = tk.Tk()

root.title("LOTTERY SYSTEM FOR BALVATIKA")

root.geometry("1200x750")

root.configure(bg="#EAF2F8")
root.option_add("*Font", "Arial 10")
style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview", rowheight=25, font=("Arial", 9))
style.configure("Treeview.Heading", font=("Arial", 9, "bold"))

header = tk.Label(
    root, text="LOTTERY SYSTEM FOR BALVATIKA",
    font=("Arial", 23, "bold"), bg="#154360", fg="white", pady=16
)
header.pack(fill="x")

form = tk.LabelFrame(
    root, text="STUDENT REGISTRATION DETAILS",
    font=("Arial", 12, "bold"), bg="#EAF2F8", padx=12, pady=10
)
form.pack(fill="x", padx=18, pady=12)

tk.Label(form, text="Application Number:", bg="#EAF2F8").grid(row=0, column=0, padx=6, pady=7, sticky="w")
app_entry = tk.Entry(form, width=24)
app_entry.grid(row=0, column=1, padx=6, pady=7)

tk.Label(form, text="Student Name:", bg="#EAF2F8").grid(row=0, column=2, padx=6, pady=7, sticky="w")
name_entry = tk.Entry(form, width=24)
name_entry.grid(row=0, column=3, padx=6, pady=7)

tk.Label(form, text="Date of Birth (DD-MM-YYYY):", bg="#EAF2F8").grid(row=1, column=0, padx=7, pady=7, sticky="w")
dob_entry = tk.Entry(form, width=24)
dob_entry.grid(row=1, column=1, padx=6, pady=7)
dob_entry.bind("<FocusOut>", update_age)

tk.Label(form, text="Age (automatic):", bg="#EAF2F8").grid(row=1, column=2, padx=6, pady=7, sticky="w")
age_var = tk.StringVar()
age_entry = tk.Entry(form, textvariable=age_var, width=24, state="readonly")
age_entry.grid(row=1, column=3, padx=6, pady=7)

tk.Label(form, text="Gender:", bg="#EAF2F8").grid(row=2, column=0, padx=6, pady=7, sticky="w")
gender_combo = ttk.Combobox(form, values=["Male", "Female", "Other"], state="readonly", width=21)
gender_combo.grid(row=2, column=1, padx=6, pady=7)

tk.Label(form, text="Aadhaar (last 4 digits only, optional):", bg="#EAF2F8").grid(row=2, column=2, padx=6, pady=7, sticky="w")
aadhaar_entry = tk.Entry(form, width=24, show="*")
aadhaar_entry.grid(row=2, column=3, padx=6, pady=7)

tk.Label(
    form, text="Use fictional sample data. Do not enter or store a full Aadhaar number.",
    bg="#EAF2F8", fg="#922B21", font=("Arial", 9)
).grid(row=3, column=0, columnspan=4, pady=4)

table_frame = tk.Frame(root)
table_frame.pack(fill="both", expand=True, padx=18, pady=5)

student_table = ttk.Treeview(table_frame, columns=FIELDS, show="headings", height=11)
for field in FIELDS:
    student_table.heading(field, text=field.upper())
    student_table.column(field, width=145, anchor="center")
student_table.column("Student Name", width=180)
student_table.pack(side="left", fill="both", expand=True)

table_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=student_table.yview)
student_table.configure(yscrollcommand=table_scroll.set)
table_scroll.pack(side="right", fill="y")

status_var = tk.StringVar(value="Total applicants: 0")
tk.Label(root, textvariable=status_var, bg="#EAF2F8", fg="#154360",
         font=("Arial", 11, "bold")).pack(pady=5)

buttons = tk.Frame(root, bg="#EAF2F8")
buttons.pack(pady=10)


def make_button(label, command, color, row, col):
    tk.Button(
        buttons, text=label, command=command, bg=color, fg="white",
        activebackground=color, font=("Arial", 9, "bold"),
        width=19, pady=8, cursor="hand2"
    ).grid(row=row, column=col, padx=5, pady=5)


make_button("ADD STUDENT", add_student, "#2874A6", 0, 0)
make_button("IMPORT CSV", import_students, "#148F77", 0, 1)
make_button("VIEW ALL STUDENTS", show_all_students, "#7D3C98", 0, 2)
make_button("CLEAR FORM", clear_form, "#566573", 0, 3)
make_button("START LOTTERY (50)", select_lottery, "#D35400", 1, 0)
make_button("SHOW WINNERS", show_winners_window, "#117864", 1, 1)
make_button("SAVE SELECTED", save_selected, "#229954", 1, 2)
make_button("SAVE WAITING LIST", save_waiting, "#5D6D7E", 1, 3)

footer = tk.Label(
    root, text="CLASS XII COMPUTER SCIENCE PROJECT",
    font=("Arial", 9, "bold"), bg="#154360", fg="white", pady=8
)
footer.pack(fill="x")

root.mainloop()
