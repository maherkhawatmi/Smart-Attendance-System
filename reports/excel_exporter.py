import sqlite3
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import os

def export_course_attendance_to_excel(course_id, output_path):
    db_path = os.path.join(os.path.dirname(__file__), "..", "database", "attendance.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT course_code, course_name, term, total_weeks FROM courses WHERE course_id = ?", (course_id,))
    course = cursor.fetchone()
    if not course:
        conn.close()
        return False, "Course not found!"

    course_code, course_name, term, total_weeks = course

    cursor.execute("""
        SELECT s.student_id, s.student_number, s.full_name
        FROM course_enrollments ce
        JOIN students s ON ce.student_id = s.student_id
        WHERE ce.course_id = ?
        ORDER BY s.student_number ASC
    """, (course_id,))
    students = cursor.fetchall()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"{course_code} Attendance"

    title_font = Font(name="Calibri", size=14, bold=True, color="1F497D")
    header_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    
    present_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    absent_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    excused_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")

    border_thin = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=total_weeks+5)
    ws['A1'] = f"{course_code} - {course_name} ({term}) 14-WEEK ATTENDANCE SHEET"
    ws['A1'].font = title_font
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    headers = ["Student No", "Full Name"] + [f"Week {w}" for w in range(1, total_weeks + 1)] + ["Total Present", "Total Absent", "Attendance %"]
    ws.append([])
    ws.append(headers)

    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=3, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row_idx = 4
    for std_id, std_num, full_name in students:
        row = [std_num, full_name]
        total_present = 0
        total_absent = 0

        for week in range(1, total_weeks + 1):
            cursor.execute("SELECT session_id, is_finalized FROM attendance_sessions WHERE course_id = ? AND week_number = ?", (course_id, week))
            session = cursor.fetchone()

            if session:
                sess_id = session[0]
                cursor.execute("SELECT status, scan_timestamp FROM attendance_records WHERE session_id = ? AND student_id = ?", (sess_id, std_id))
                record = cursor.fetchone()

                if record:
                    status, scan_time = record
                    if status == 'PRESENT':
                        time_str = scan_time.split(" ")[1][:5] if " " in scan_time else scan_time
                        row.append(f"Present ({time_str})")
                        total_present += 1
                    elif status == 'EXCUSED':
                        row.append("Excused")
                        total_present += 1
                    else:
                        row.append("Absent")
                        total_absent += 1
                else:
                    if session[1]:
                        row.append("Absent")
                        total_absent += 1
                    else:
                        row.append("Open")
            else:
                row.append("—")

        total_sessions = total_present + total_absent
        pct = f"{(total_present / total_sessions * 100):.1f}%" if total_sessions > 0 else "0%"

        row.extend([total_present, total_absent, pct])
        ws.append(row)

        for col_num in range(1, len(row) + 1):
            cell = ws.cell(row=row_idx, column=col_num)
            cell.border = border_thin
            cell.alignment = Alignment(horizontal='center', vertical='center')

            val = str(cell.value)
            if "Present" in val:
                cell.fill = present_fill
            elif val == "Absent":
                cell.fill = absent_fill
            elif val == "Excused":
                cell.fill = excused_fill

        row_idx += 1

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    wb.save(output_path)
    conn.close()
    return True, f"Excel report generated: {output_path}"