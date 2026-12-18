from flask import Flask, request, jsonify
from datetime import datetime
import sys
import os

# Veritabanı modülünü içe aktarma
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from database.db_manager import get_connection, init_db

app = Flask(__name__)

# Sunucu başlarken veritabanı yapısını kontrol et
init_db()

@app.route('/api/scan', methods=['POST'])
def handle_scan():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('card_uid'), str) or not data['card_uid'].strip():
        return jsonify({"status": "INVALID_DATA", "message": "Eksik veri"}), 400

    card_uid = data['card_uid'].strip().upper()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    conn.execute("BEGIN IMMEDIATE")
    cursor = conn.cursor()

    # 1. Aktif (kapatılmamış) bir ders oturumu var mı?
    cursor.execute("SELECT session_id, course_id FROM attendance_sessions WHERE is_finalized = 0 ORDER BY session_id DESC LIMIT 1")
    active_session = cursor.fetchone()

    if not active_session:
        conn.close()
        return jsonify({"status": "NO_ACTIVE_SESSION", "message": "Aktif yoklama oturumu yok!"}), 400

    session_id, course_id = active_session

    # 2. Kart UID sistemde bir öğrenciye tanımlı mı?
    cursor.execute("""
        SELECT s.student_id, s.full_name 
        FROM rfid_cards c 
        JOIN students s ON c.student_id = s.student_id 
        WHERE c.card_uid = ?
    """, (card_uid,))
    student = cursor.fetchone()

    if not student:
        conn.close()
        return jsonify({"status": "UNKNOWN_CARD", "message": "Tanimlanmamis Kart!"}), 404

    student_id, student_name = student

    # 3. Öğrenci bu derse kayıtlı mı?
    cursor.execute("SELECT enrollment_id FROM course_enrollments WHERE course_id = ? AND student_id = ?", (course_id, student_id))
    if not cursor.fetchone():
        conn.close()
        return jsonify({"status": "NOT_ENROLLED", "message": "Ogrenci bu derse kayitli degil!"}), 403

    # 4. Bu oturumda zaten yoklama verilmiş mi?
    cursor.execute("SELECT record_id FROM attendance_records WHERE session_id = ? AND student_id = ?", (session_id, student_id))
    if cursor.fetchone():
        conn.close()
        return jsonify({"status": "ALREADY_EXISTS", "message": "Zaten Yoklama Verildi!", "student_name": student_name}), 409

    # 5. Yoklama kaydını veritabanına ekle
    cursor.execute("""
        INSERT INTO attendance_records (session_id, student_id, scan_timestamp, status, is_manual)
        VALUES (?, ?, ?, 'PRESENT', 0)
    """, (session_id, student_id, now_str))

    conn.commit()
    conn.close()

    if sys.stdout is not None:
        print(f"[{now_str}] Attendance received")
    return jsonify({
        "status": "SUCCESS",
        "message": "Yoklama Basarili",
        "student_name": student_name
    }), 200

if __name__ == '__main__':
    if sys.stdout is not None:
        print("--------------------------------------------------")
        print(" Starting Smart Attendance server...")
        print(" Port: 5000 (Local Network)")
        print("--------------------------------------------------")
    app.run(host=os.environ.get('ATTENDANCE_HOST', '127.0.0.1'), port=5000, debug=False, use_reloader=False)
