import customtkinter as ctk
import sqlite3
import os
import sys
from tkinter import messagebox, ttk
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from reports.excel_exporter import export_course_attendance_to_excel
from database.db_manager import init_db

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class AttendanceApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Smart Attendance System - Instructor Dashboard")
        self.geometry("1350x750")

        # Pencere kapatılınca arka plan sunucusunu öldür
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.db_path = os.path.join(os.path.dirname(__file__), "..", "database", "attendance.db")
        self.courses_dict = {}
        self.selected_course_id = 1
        self.selected_week = 1

        init_db()
        self.create_widgets()
        self.load_courses()
        self.load_attendance_table()
        
        self.after(3000, self.auto_refresh_table)

    def create_widgets(self):
        top_frame = ctk.CTkFrame(self, corner_radius=10)
        top_frame.pack(fill="x", padx=15, pady=10)

        ctk.CTkLabel(top_frame, text="Select Course:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(15, 5), pady=15)
        self.course_combo = ctk.CTkComboBox(top_frame, width=350, command=self.on_course_change)
        self.course_combo.pack(side="left", padx=5, pady=15)

        ctk.CTkLabel(top_frame, text="Active Week:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(15, 5), pady=15)
        self.week_combo = ctk.CTkComboBox(top_frame, width=120, values=[f"Week {i}" for i in range(1, 15)], command=self.on_week_change)
        self.week_combo.pack(side="left", padx=5, pady=15)

        self.session_status_label = ctk.CTkLabel(top_frame, text="Session: LOADING", font=ctk.CTkFont(weight="bold"))
        self.session_status_label.pack(side="left", padx=15, pady=15)

        self.btn_session = ctk.CTkButton(top_frame, text="▶ Start Session", fg_color="#2E7D32", hover_color="#1B5E20", command=self.toggle_session)
        self.btn_session.pack(side="right", padx=10, pady=15)

        excel_btn = ctk.CTkButton(top_frame, text="📊 Export Excel Report", fg_color="#1F7244", hover_color="#144A2C", command=self.export_excel)
        excel_btn.pack(side="right", padx=10, pady=15)

        table_frame = ctk.CTkFrame(self, corner_radius=10)
        table_frame.pack(fill="both", expand=True, padx=15, pady=10)

        columns = ["std_num", "name"] + [f"w{i}" for i in range(1, 15)] + ["total_p", "total_a", "pct"]
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=18)

        self.tree.heading("std_num", text="Student ID")
        self.tree.column("std_num", width=95, anchor="center")
        
        self.tree.heading("name", text="Full Name")
        self.tree.column("name", width=180, anchor="w")

        for i in range(1, 15):
            self.tree.heading(f"w{i}", text=f"Week {i}")
            self.tree.column(f"w{i}", width=80, anchor="center")

        self.tree.heading("total_p", text="Present")
        self.tree.column("total_p", width=60, anchor="center")

        self.tree.heading("total_a", text="Absent")
        self.tree.column("total_a", width=60, anchor="center")

        self.tree.heading("pct", text="Ratio %")
        self.tree.column("pct", width=70, anchor="center")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<Double-1>", self.on_double_click)

        info_label = ctk.CTkLabel(self, text="💡 Tip: Double-click a student row to manually mark attendance as Present.", font=ctk.CTkFont(size=12))
        info_label.pack(side="bottom", pady=5)

    def load_courses(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT course_id, course_code, course_name FROM courses ORDER BY course_id ASC")
        courses = cursor.fetchall()
        
        if courses:
            self.courses_dict = {f"{c[1]} - {c[2]}": c[0] for c in courses}
            combo_values = list(self.courses_dict.keys())
            self.course_combo.configure(values=combo_values)
            self.course_combo.set(combo_values[0])
            self.selected_course_id = courses[0][0]
        conn.close()

    def on_course_change(self, choice):
        self.selected_course_id = self.courses_dict.get(choice, 1)
        self.load_attendance_table()

    def on_week_change(self, choice):
        self.selected_week = int(choice.replace("Week ", ""))
        self.load_attendance_table()

    def check_session_status(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT session_id, is_finalized FROM attendance_sessions WHERE course_id = ? AND week_number = ?", (self.selected_course_id, self.selected_week))
        sess = cursor.fetchone()
        conn.close()

        if not sess:
            self.session_status_label.configure(text=f"Week {self.selected_week}: CLOSED", text_color="#FF9800")
            self.btn_session.configure(text="▶ Start Session", fg_color="#2E7D32", hover_color="#1B5E20")
            return None
        elif sess[1] == 0:
            self.session_status_label.configure(text=f"Week {self.selected_week}: ACTIVE (Scanning)", text_color="#4CAF50")
            self.btn_session.configure(text="⏹ Close Session", fg_color="#D32F2F", hover_color="#9A0007")
            return sess[0]
        else:
            self.session_status_label.configure(text=f"Week {self.selected_week}: COMPLETED", text_color="#F44336")
            self.btn_session.configure(text="🔄 Reopen Session", fg_color="#0288D1", hover_color="#01579B")
            return sess[0]

    def toggle_session(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT session_id, is_finalized FROM attendance_sessions WHERE course_id = ? AND week_number = ?", (self.selected_course_id, self.selected_week))
        sess = cursor.fetchone()

        if not sess:
            cursor.execute("UPDATE attendance_sessions SET is_finalized = 1 WHERE is_finalized = 0")
            cursor.execute("INSERT INTO attendance_sessions (course_id, week_number, session_date, is_finalized) VALUES (?, ?, DATE('now'), 0)", (self.selected_course_id, self.selected_week))
            conn.commit()
            messagebox.showinfo("Success", f"Attendance session for Week {self.selected_week} has been STARTED!")
        elif sess[1] == 0:
            cursor.execute("UPDATE attendance_sessions SET is_finalized = 1 WHERE session_id = ?", (sess[0],))
            conn.commit()
            messagebox.showinfo("Completed", f"Session for Week {self.selected_week} CLOSED. Absentees finalized.")
        else:
            cursor.execute("UPDATE attendance_sessions SET is_finalized = 1 WHERE is_finalized = 0")
            cursor.execute("UPDATE attendance_sessions SET is_finalized = 0 WHERE session_id = ?", (sess[0],))
            conn.commit()
            messagebox.showinfo("Reopened", f"Session for Week {self.selected_week} REOPENED!")

        conn.close()
        self.load_attendance_table()

    def load_attendance_table(self):
        self.check_session_status()
        for row in self.tree.get_children():
            self.tree.delete(row)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT s.student_id, s.student_number, s.full_name
            FROM course_enrollments ce
            JOIN students s ON ce.student_id = s.student_id
            WHERE ce.course_id = ?
            ORDER BY s.student_number ASC
        """, (self.selected_course_id,))
        students = cursor.fetchall()

        for std_id, std_num, full_name in students:
            row_data = [std_num, full_name]
            total_p = 0
            total_a = 0

            for week in range(1, 15):
                cursor.execute("SELECT session_id, is_finalized FROM attendance_sessions WHERE course_id = ? AND week_number = ?", (self.selected_course_id, week))
                session = cursor.fetchone()

                if session:
                    sess_id, is_finalized = session
                    cursor.execute("SELECT status, scan_timestamp FROM attendance_records WHERE session_id = ? AND student_id = ?", (sess_id, std_id))
                    rec = cursor.fetchone()

                    if rec:
                        status, scan_time = rec
                        if status == 'PRESENT':
                            time_str = scan_time.split(" ")[1][:5] if " " in scan_time else scan_time
                            row_data.append(f"✓ {time_str}")
                            total_p += 1
                        elif status == 'EXCUSED':
                            row_data.append("Excused")
                            total_p += 1
                        else:
                            row_data.append("✗ Absent")
                            total_a += 1
                    else:
                        if is_finalized:
                            row_data.append("✗ Absent")
                            total_a += 1
                        else:
                            row_data.append("— Open")
                else:
                    row_data.append("—")

            total_s = total_p + total_a
            pct = f"{(total_p / total_s * 100):.0f}%" if total_s > 0 else "0%"
            row_data.extend([total_p, total_a, pct])

            self.tree.insert("", "end", values=row_data, tags=(std_id,))

        conn.close()

    def auto_refresh_table(self):
        self.load_attendance_table()
        self.after(3000, self.auto_refresh_table)

    def export_excel(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT course_code FROM courses WHERE course_id = ?", (self.selected_course_id,))
        c_code = cursor.fetchone()[0]
        conn.close()

        output_file = os.path.join(os.path.dirname(__file__), "..", "reports", f"{c_code}_14_Week_Attendance.xlsx")
        success, msg = export_course_attendance_to_excel(self.selected_course_id, output_file)
        if success:
            messagebox.showinfo("Excel Generated", f"Attendance Report Created for {c_code}!\nOpening file...")
            if hasattr(os, "startfile"):
                os.startfile(os.path.abspath(output_file))
        else:
            messagebox.showerror("Error", msg)

    def on_double_click(self, event):
        item = self.tree.selection()
        if not item:
            return
        
        std_id = self.tree.item(item[0], "tags")[0]
        std_name = self.tree.item(item[0], "values")[1]

        if messagebox.askyesno("Manual Override", f"Mark {std_name} as 'PRESENT' for Week {self.selected_week}?"):
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT session_id FROM attendance_sessions WHERE course_id = ? AND week_number = ?", (self.selected_course_id, self.selected_week))
            sess = cursor.fetchone()
            if sess:
                sess_id = sess[0]
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("""
                    INSERT OR REPLACE INTO attendance_records (session_id, student_id, scan_timestamp, status, is_manual)
                    VALUES (?, ?, ?, 'PRESENT', 1)
                """, (sess_id, std_id, now_str))
                conn.commit()
                messagebox.showinfo("Success", "Manual record added!")
                self.load_attendance_table()
            else:
                messagebox.showwarning("Warning", "Start an active session for this week first.")
            conn.close()

    def on_closing(self):
        # The launcher owns the server process and closes only that process.
        self.destroy()

if __name__ == "__main__":
    app = AttendanceApp()
    app.mainloop()
