import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import cv2
import face_recognition
import pickle
from datetime import datetime, date
from database import get_db, get_setting, set_setting, write_audit_log, save_spoof_attempt
import threading
import os
import shutil
from PIL import Image, ImageTk
from registration_window import RegistrationWindow
from liveness_detection import LivenessDetector

# ── optional dependencies (graceful degradation) ──────────────────────────────
try:
    import pyttsx3
    _TTS_AVAILABLE = True
except ImportError:
    _TTS_AVAILABLE = False

try:
    from deepface import DeepFace
    _EMOTION_AVAILABLE = True
except ImportError:
    _EMOTION_AVAILABLE = False

# ── theme palettes ─────────────────────────────────────────────────────────────
THEMES = {
    'light': {
        'primary': '#3498db', 'secondary': '#2ecc71', 'danger': '#e74c3c',
        'warning': '#f39c12', 'dark': '#2c3e50', 'light': '#ecf0f1',
        'white': '#ffffff', 'gray': '#95a5a6', 'success': '#27ae60',
        'info': '#17a2b8', 'bg': '#ecf0f1', 'card': '#ffffff',
        'text': '#2c3e50', 'subtext': '#7f8c8d',
    },
    'dark': {
        'primary': '#2980b9', 'secondary': '#27ae60', 'danger': '#c0392b',
        'warning': '#e67e22', 'dark': '#1a252f', 'light': '#2c3e50',
        'white': '#1e272e', 'gray': '#636e72', 'success': '#00b894',
        'info': '#0984e3', 'bg': '#1a252f', 'card': '#2d3436',
        'text': '#dfe6e9', 'subtext': '#b2bec3',
    },
}

# ── admin gate decorator ───────────────────────────────────────────────────────
def require_admin(func):
    """Decorator: prompt for admin password before executing the wrapped method."""
    def wrapper(self, *args, **kwargs):
        pwd = get_setting('admin_password', 'admin123')
        entered = simpledialog.askstring(
            "🔐 Admin Login", "Enter admin password:", show='*', parent=self.root
        )
        if entered is None:
            return
        if entered != pwd:
            messagebox.showerror("Access Denied", "❌ Incorrect password!", parent=self.root)
            write_audit_log('FAILED_LOGIN', 'admin_panel', details='Wrong password entered')
            return
        return func(self, *args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper


class AttendanceSystemGUI:
    """Main GUI Application"""

    def __init__(self, root):
        self.root = root
        self._tts_engine = None
        self._tts_lock = threading.Lock()
        self.setup_window()
        self.setup_variables()
        self.load_encodings()
        self.create_interface()

    # ── window / style setup ──────────────────────────────────────────────────

    def setup_window(self):
        self.root.title("🎯 Face Recognition Attendance System")
        self.root.geometry("1400x900")
        self.root.state('zoomed')
        theme_name = get_setting('theme', 'light')
        self.colors = THEMES.get(theme_name, THEMES['light'])
        self.root.configure(bg=self.colors['dark'])

    def setup_variables(self):
        self.camera_running = False
        self.cap = None
        self.marked_today = set()
        self.liveness_detector = LivenessDetector()
        self.liveness_enabled = True
        self.pending_recognition = {}
        self.data = None
        self.registration_window = None
        self.current_camera_index = int(get_setting('camera_index', '0'))
        self.available_cameras = self._detect_cameras()
        self.emotion_enabled = get_setting('emotion_enabled', '0') == '1'
        self.voice_enabled = get_setting('voice_enabled', '1') == '1'
        self._spoof_dir = 'spoof_snapshots'
        os.makedirs(self._spoof_dir, exist_ok=True)

    def _detect_cameras(self):
        """Probe indices 0-4 for available cameras."""
        found = []
        for i in range(5):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if cap.isOpened():
                found.append(i)
                cap.release()
        return found if found else [0]

    def load_encodings(self):
        try:
            self.data = pickle.load(open("encodings/face_encodings.pkl", "rb"))
        except FileNotFoundError:
            messagebox.showwarning("Warning", "Face encodings not found. Please generate encodings first.")
            self.data = {"encodings": [], "names": []}

    # ── interface creation ────────────────────────────────────────────────────

    def create_interface(self):
        self.configure_styles()
        self.create_header()
        main_container = tk.Frame(self.root, bg=self.colors['bg'])
        main_container.pack(fill='both', expand=True, padx=20, pady=20)
        self.notebook = ttk.Notebook(main_container, style='TNotebook')
        self.notebook.pack(fill='both', expand=True)
        self.create_camera_tab()
        self.create_attendance_tab()
        self.create_employee_tab()
        self.create_analytics_tab()
        self.create_audit_tab()
        self.create_settings_tab()
        self.schedule_attendance_refresh()

    def configure_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        c = self.colors
        style.configure('TNotebook', background=c['dark'])
        style.configure('TNotebook.Tab', background=c['gray'],
                        foreground=c['white'], padding=[20, 10],
                        font=('Segoe UI', 11, 'bold'))
        style.map('TNotebook.Tab',
                  background=[('selected', c['primary'])],
                  foreground=[('selected', c['white'])])
        style.configure('Card.TFrame', background=c['card'], relief='raised', borderwidth=2)
        style.configure("Treeview", background=c['light'],
                        foreground=c['text'], fieldbackground=c['light'],
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=c['primary'],
                        foreground=c['white'], font=("Segoe UI", 11, "bold"))

    def create_header(self):
        header_frame = tk.Frame(self.root, bg=self.colors['dark'], height=100)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        title_frame = tk.Frame(header_frame, bg=self.colors['dark'])
        title_frame.pack(expand=True)
        tk.Label(title_frame, text="🎯 Face Recognition Attendance System",
                 font=("Segoe UI", 24, "bold"),
                 bg=self.colors['dark'], fg=self.colors['white']).pack(pady=20)


    # ── tab creation ─────────────────────────────────────────────────────────

    def create_camera_tab(self):
        from gui_components import CameraTab
        CameraTab(self).create()

    def create_attendance_tab(self):
        from gui_components import AttendanceTab
        AttendanceTab(self).create()

    def create_employee_tab(self):
        from gui_components import EmployeeTab
        EmployeeTab(self).create()

    def create_analytics_tab(self):
        from gui_components import AnalyticsTab
        AnalyticsTab(self).create()

    def create_audit_tab(self):
        from gui_components import AuditTab
        AuditTab(self).create()

    def create_settings_tab(self):
        from gui_components import SettingsTab
        SettingsTab(self).create()

    # ── TTS helper ────────────────────────────────────────────────────────────

    def _speak(self, text):
        """Speak text in a daemon thread so it never blocks the UI."""
        if not self.voice_enabled or not _TTS_AVAILABLE:
            return
        def _run():
            with self._tts_lock:
                try:
                    engine = pyttsx3.init()
                    engine.setProperty('rate', 160)
                    engine.say(text)
                    engine.runAndWait()
                    engine.stop()
                except Exception:
                    pass
        t = threading.Thread(target=_run, daemon=True)
        t.start()

    # ── camera controls ───────────────────────────────────────────────────────

    def start_camera(self):
        if not self.camera_running:
            self.camera_running = True
            self.cap = cv2.VideoCapture(self.current_camera_index, cv2.CAP_DSHOW)
            self.start_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            self.status_label.config(text="📷 Camera: Running", fg=self.colors['success'])
            self.marked_today.clear()
            self.refresh_today_attendance()
            self.camera_thread = threading.Thread(target=self.camera_loop, daemon=True)
            self.camera_thread.start()

    def stop_camera(self):
        self.camera_running = False
        if self.cap:
            self.cap.release()
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.status_label.config(text="📷 Camera: Stopped", fg=self.colors['danger'])
        self.recognition_label.config(text="👤 No face detected", fg=self.colors['gray'])
        self.camera_label.config(image='',
                                 text="📹 Camera feed will appear here\n\nClick 'Start Camera' to begin")
        self.refresh_today_attendance()

    def switch_camera(self, idx):
        """Hot-swap to a different camera index."""
        was_running = self.camera_running
        if was_running:
            self.stop_camera()
        self.current_camera_index = idx
        set_setting('camera_index', str(idx))
        if was_running:
            self.root.after(300, self.start_camera)

    def toggle_liveness(self):
        self.liveness_enabled = self.liveness_var.get()
        if not self.liveness_enabled:
            self.liveness_detector.reset()

    def toggle_emotion(self):
        self.emotion_enabled = self.emotion_var.get()
        set_setting('emotion_enabled', '1' if self.emotion_enabled else '0')

    def toggle_voice(self):
        self.voice_enabled = self.voice_var.get()
        set_setting('voice_enabled', '1' if self.voice_enabled else '0')


    # ── main camera loop ──────────────────────────────────────────────────────

    def camera_loop(self):
        """Frame processing: recognition + liveness + emotion + spoof logging."""
        spoof_candidates = {}   # name -> consecutive_failed_frames

        while self.camera_running:
            ret, frame = self.cap.read()
            if not ret:
                break

            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

            face_locations = face_recognition.face_locations(rgb_small)
            face_encodings = face_recognition.face_encodings(rgb_small, face_locations)

            quality_feedback = self.analyze_frame_quality(frame, face_locations)

            liveness_status = "Liveness detection disabled"
            if self.liveness_enabled and len(face_locations) > 0:
                _, _ear, liveness_status = self.liveness_detector.detect_blink(frame)

            recognized_names = []

            if len(face_locations) == 0:
                self.liveness_detector.reset()
                self.root.after(0, lambda: self.update_recognition_status(quality_feedback, "gray"))
            else:
                for face_encoding in face_encodings:
                    matches = face_recognition.compare_faces(self.data["encodings"], face_encoding)
                    name = "Unknown"

                    if True in matches:
                        first_match_index = matches.index(True)
                        name = self.data["names"][first_match_index]

                    recognized_names.append(name)

                    if name == "Unknown":
                        self.liveness_detector.reset()
                        self.root.after(0, lambda: self.update_recognition_status(
                            "❌ Unknown face — register first", "red"))
                        # Unknown face alert (once per session per unknown)
                        self._alert_unknown_face(frame)
                        continue

                    if name in self.marked_today:
                        self.root.after(0, lambda n=name: self.update_recognition_status(
                            f"{n} — Already Marked Today", "orange"))
                        continue

                    # Liveness gate
                    if self.liveness_enabled and not self.liveness_detector.is_person_live():
                        self.root.after(0, lambda n=name, s=liveness_status:
                            self.update_recognition_status(f"{n} — {s}", "orange"))

                        # Spoof snapshot after 60 consecutive failed frames
                        spoof_candidates[name] = spoof_candidates.get(name, 0) + 1
                        if spoof_candidates[name] >= 60:
                            self._save_spoof_snapshot(frame, name)
                            spoof_candidates[name] = 0
                        continue

                    spoof_candidates.pop(name, None)

                    # Emotion detection (runs in background thread, non-blocking)
                    emotion = ''
                    if self.emotion_enabled and _EMOTION_AVAILABLE:
                        emotion = self._detect_emotion_async(frame)

                    success = self.mark_attendance(name, emotion=emotion)
                    if success:
                        self.marked_today.add(name)
                        self.liveness_detector.reset()
                        self.root.after(0, self.refresh_today_attendance)
                        self.root.after(100, self.refresh_attendance_table)
                        status_text = f"✓ {name} — Attendance Marked"
                        if emotion:
                            status_text += f" ({emotion})"
                        self.root.after(0, lambda t=status_text:
                            self.update_recognition_status(t, "green"))
                        self._speak(f"Welcome, {name}")
                    else:
                        self.marked_today.add(name)
                        self.root.after(0, lambda n=name:
                            self.update_recognition_status(f"{n} — Already Marked Today", "orange"))

            # ── draw overlays ────────────────────────────────────────────────
            for i, (top, right, bottom, left) in enumerate(face_locations):
                top *= 4; right *= 4; bottom *= 4; left *= 4
                face_roi = frame[top:bottom, left:right]
                face_quality = self.analyze_face_quality(face_roi)
                label = recognized_names[i] if i < len(recognized_names) else "Unknown"
                color = (0, 255, 0) if label not in ('Unknown', '') else (0, 0, 255)
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
                cv2.putText(frame, label, (left + 6, bottom - 6),
                            cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)
                if face_quality != "Good":
                    cv2.rectangle(frame, (left, top - 25), (right, top), (0, 165, 255), cv2.FILLED)
                    cv2.putText(frame, face_quality, (left + 6, top - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                if self.liveness_enabled and label != "Unknown":
                    lc = (0, 255, 0) if self.liveness_detector.is_person_live() else (255, 165, 0)
                    y0 = top - 50 if face_quality != "Good" else top - 25
                    cv2.rectangle(frame, (left, y0), (right, y0 + 25), lc, cv2.FILLED)
                    short = liveness_status[:22] + "…" if len(liveness_status) > 22 else liveness_status
                    cv2.putText(frame, short, (left + 6, y0 + 18),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_resized = cv2.resize(frame_rgb, (640, 480))
            img = Image.fromarray(frame_resized)
            imgtk = ImageTk.PhotoImage(image=img)
            self.root.after(0, self.update_camera_display, imgtk)


    # ── alert / spoof helpers ─────────────────────────────────────────────────

    def _alert_unknown_face(self, frame):
        """Fire an unknown-face alert once per 5-second window."""
        now = datetime.now()
        last = getattr(self, '_last_unknown_alert', None)
        if last and (now - last).total_seconds() < 5:
            return
        self._last_unknown_alert = now
        self.root.after(0, lambda: self._show_unknown_alert())

    def _show_unknown_alert(self):
        top = tk.Toplevel(self.root)
        top.title("⚠️ Unknown Face")
        top.configure(bg=self.colors['danger'])
        top.geometry("320x120")
        top.attributes('-topmost', True)
        tk.Label(top, text="⚠️  Unregistered face detected!",
                 font=("Segoe UI", 13, "bold"),
                 bg=self.colors['danger'], fg='white').pack(pady=20)
        tk.Button(top, text="Dismiss", command=top.destroy,
                  bg='white', fg=self.colors['danger'],
                  font=("Segoe UI", 11, "bold"), relief='flat').pack()
        top.after(4000, lambda: top.destroy() if top.winfo_exists() else None)

    def _save_spoof_snapshot(self, frame, emp_id='Unknown'):
        """Save a snapshot of a failed liveness check."""
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        path = os.path.join(self._spoof_dir, f"spoof_{emp_id}_{ts}.jpg")
        cv2.imwrite(path, frame)
        save_spoof_attempt(path, emp_id)
        write_audit_log('SPOOF_ATTEMPT', emp_id, details=f'Snapshot: {path}')

    def _detect_emotion_async(self, frame):
        """Return cached emotion; refresh in background thread."""
        if not hasattr(self, '_emotion_cache'):
            self._emotion_cache = ''
            self._emotion_busy = False

        if not self._emotion_busy:
            self._emotion_busy = True
            f_copy = frame.copy()

            def _run():
                try:
                    result = DeepFace.analyze(f_copy, actions=['emotion'],
                                              enforce_detection=False, silent=True)
                    self._emotion_cache = result[0]['dominant_emotion'] if result else ''
                except Exception:
                    self._emotion_cache = ''
                finally:
                    self._emotion_busy = False

            threading.Thread(target=_run, daemon=True).start()

        return self._emotion_cache

    # ── frame/face quality ────────────────────────────────────────────────────

    def analyze_frame_quality(self, frame, face_locations):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        brightness = cv2.mean(gray)[0]
        contrast = cv2.meanStdDev(gray)[1][0][0]
        if len(face_locations) == 0:
            if brightness < 50:
                return "💡 Too dark — improve lighting"
            elif brightness > 200:
                return "☀️ Too bright — reduce lighting"
            elif contrast < 30:
                return "📷 Low contrast — adjust angle"
            return "👤 No face detected"
        if brightness < 60:
            return "💡 Face detected but too dark"
        elif brightness > 190:
            return "☀️ Face detected but too bright"
        return "Face detected - Good quality"

    def analyze_face_quality(self, face_roi):
        if face_roi.size == 0:
            return "No Face"
        gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
        bright = cv2.mean(gray)[0]
        contrast = cv2.meanStdDev(gray)[1][0][0]
        lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        if bright < 50:
            return "Too Dark"
        elif bright > 200:
            return "Too Bright"
        elif contrast < 20:
            return "Low Contrast"
        elif lap_var < 100:
            return "Blurry"
        return "Good"

    def update_camera_display(self, imgtk):
        self.camera_label.config(image=imgtk, text="")
        self.camera_label.image = imgtk

    def update_recognition_status(self, text, color):
        color_map = {'green': self.colors['success'], 'orange': self.colors['warning'],
                     'red': self.colors['danger'], 'gray': self.colors['gray']}
        self.recognition_label.config(text=f"👤 {text}", fg=color_map.get(color, color))


    # ── attendance DB methods ─────────────────────────────────────────────────

    def mark_attendance(self, emp_id, emotion=''):
        """Insert attendance; flag late if after work_start_time."""
        try:
            db = get_db()
            cursor = db.cursor()
            today_str = datetime.now().date().strftime('%Y-%m-%d')
            now_str = datetime.now().time().strftime('%H:%M:%S')

            cursor.execute("SELECT * FROM attendance WHERE emp_id=? AND date=?", (emp_id, today_str))
            if cursor.fetchone():
                cursor.close(); db.close()
                return False

            # Late detection
            work_start = get_setting('work_start_time', '09:00')
            is_late = 1 if now_str > work_start + ':00' else 0

            cursor.execute(
                "INSERT INTO attendance (emp_id, date, time, status, emotion, is_late) VALUES (?,?,?,?,?,?)",
                (emp_id, today_str, now_str, "Present", emotion, is_late)
            )
            db.commit()
            late_note = " (LATE)" if is_late else ""
            write_audit_log('ATTENDANCE_MARKED', emp_id, details=f'Time:{now_str}{late_note}')
            cursor.close(); db.close()
            return True
        except Exception as e:
            print(f"❌ mark_attendance error: {e}")
            return False

    def refresh_today_attendance(self):
        try:
            db = get_db()
            cursor = db.cursor()
            today = datetime.now().date().strftime('%Y-%m-%d')
            cursor.execute(
                "SELECT emp_id, time, is_late FROM attendance WHERE date=? ORDER BY time", (today,))
            records = cursor.fetchall()
            self.today_listbox.delete(0, tk.END)
            for r in records:
                flag = " ⏰ LATE" if r[2] else ""
                self.today_listbox.insert(tk.END, f"{r[0]} — {r[1]}{flag}")
            cursor.close(); db.close()
        except Exception as e:
            print(f"Error refreshing today: {e}")

    def show_all_attendance(self):
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute("SELECT * FROM attendance ORDER BY date DESC, time DESC")
            records = cursor.fetchall()
            for item in self.attendance_tree.get_children():
                self.attendance_tree.delete(item)
            for rec in records:
                # columns: id, emp_id, date, time, status, emotion, is_late, created_at
                late_flag = "⏰ Late" if rec[6] else ""
                emotion_str = rec[5] or ''
                row = (rec[1], rec[2], rec[3], rec[4], emotion_str, late_flag)
                self.attendance_tree.insert('', 'end', values=row)
            if hasattr(self, 'records_count_label'):
                self.records_count_label.config(text=f"📈 Total Records: {len(records)}")
            cursor.close(); db.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load records: {e}")

    def refresh_attendance_table(self):
        if hasattr(self, 'attendance_tree'):
            self.show_all_attendance()

    def force_refresh_attendance(self):
        self.show_all_attendance()
        messagebox.showinfo("Refreshed", "✅ Attendance records refreshed!")

    def clear_attendance_display(self):
        for item in self.attendance_tree.get_children():
            self.attendance_tree.delete(item)
        if hasattr(self, 'records_count_label'):
            self.records_count_label.config(text="📈 Total Records: 0")
        messagebox.showinfo("Cleared", "Display cleared. Click Refresh to reload.")

    @require_admin
    def clear_all_attendance_records(self):
        if not messagebox.askyesno("⚠️ Confirm",
                                   "Delete ALL attendance records? This cannot be undone!",
                                   icon='warning'):
            return
        db = get_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM attendance")
        db.commit()
        cursor.close(); db.close()
        write_audit_log('CLEAR_ALL_ATTENDANCE', 'attendance table')
        for item in self.attendance_tree.get_children():
            self.attendance_tree.delete(item)
        if hasattr(self, 'records_count_label'):
            self.records_count_label.config(text="📈 Total Records: 0")
        self.marked_today.clear()
        self.refresh_today_attendance()
        messagebox.showinfo("Done", "All records deleted.")

    def schedule_attendance_refresh(self):
        self.refresh_today_attendance()
        self.root.after(30000, self.schedule_attendance_refresh)


    # ── export methods ────────────────────────────────────────────────────────

    def export_all_data(self):
        """Export to CSV (always) and Excel (if openpyxl available)."""
        try:
            import csv, os
            os.makedirs("backup", exist_ok=True)
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            db = get_db()
            cursor = db.cursor()
            cursor.execute("SELECT * FROM attendance ORDER BY date DESC, time DESC")
            records = cursor.fetchall()
            cursor.close(); db.close()

            # ── CSV ──
            csv_path = f"backup/attendance_export_{ts}.csv"
            with open(csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'Employee_ID', 'Date', 'Time', 'Status',
                                 'Emotion', 'Is_Late', 'Created_At'])
                writer.writerows(records)

            # ── Excel ──
            try:
                import openpyxl
                from openpyxl.styles import Font, PatternFill, Alignment
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "Attendance"
                headers = ['ID', 'Employee ID', 'Date', 'Time', 'Status',
                           'Emotion', 'Late?', 'Created At']
                hdr_fill = PatternFill("solid", fgColor="3498DB")
                hdr_font = Font(bold=True, color="FFFFFF")
                for col, h in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=h)
                    cell.fill = hdr_fill
                    cell.font = hdr_font
                    cell.alignment = Alignment(horizontal='center')
                for row_data in records:
                    ws.append(list(row_data))
                for col in ws.columns:
                    ws.column_dimensions[col[0].column_letter].width = 18
                xlsx_path = f"backup/attendance_export_{ts}.xlsx"
                wb.save(xlsx_path)
                extra = f"\n📊 Excel: {xlsx_path}"
            except Exception:
                xlsx_path = None
                extra = "\n(Excel export unavailable — openpyxl not found)"

            write_audit_log('EXPORT', 'attendance', details=csv_path)
            messagebox.showinfo("Export Complete",
                                f"✅ Exported {len(records)} records\n"
                                f"📄 CSV: {csv_path}{extra}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

    # ── employee methods ──────────────────────────────────────────────────────

    def refresh_employee_list(self):
        self.employee_listbox.delete(0, tk.END)
        count = 0
        if os.path.exists("dataset"):
            for folder in sorted(os.listdir("dataset")):
                path = os.path.join("dataset", folder)
                if os.path.isdir(path):
                    imgs = len([f for f in os.listdir(path)
                                if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
                    self.employee_listbox.insert(tk.END, f"👤 {folder} ({imgs} images)")
                    count += 1
        if hasattr(self, 'emp_count_label'):
            self.emp_count_label.config(text=f"👤 Total Employees: {count}")

    def generate_encodings(self):
        from core_functions import EncodingGenerator
        EncodingGenerator(self).generate()
        write_audit_log('GENERATE_ENCODINGS', 'face_encodings.pkl')

    @require_admin
    def delete_selected_employee(self):
        selection = self.employee_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an employee to delete!")
            return
        text = self.employee_listbox.get(selection[0])
        emp_name = text.split("👤 ")[1].split(" (")[0]
        if not messagebox.askyesno("Confirm",
                                   f"Delete '{emp_name}'?\nPhotos and encodings will be removed."):
            return
        emp_folder = f"dataset/{emp_name}"
        if os.path.exists(emp_folder):
            shutil.rmtree(emp_folder)
        if os.path.exists("encodings/face_encodings.pkl"):
            data = pickle.load(open("encodings/face_encodings.pkl", "rb"))
            pairs = [(e, n) for e, n in zip(data["encodings"], data["names"]) if n != emp_name]
            new_data = {"encodings": [p[0] for p in pairs], "names": [p[1] for p in pairs]}
            with open("encodings/face_encodings.pkl", "wb") as f:
                pickle.dump(new_data, f)
            self.data = new_data
        write_audit_log('DELETE_EMPLOYEE', emp_name)
        self.refresh_employee_list()
        messagebox.showinfo("Deleted", f"'{emp_name}' deleted. Attendance history preserved.")

    @require_admin
    def open_registration_window(self):
        if self.registration_window is None:
            self.registration_window = RegistrationWindow(self)
        self.registration_window.open_window()


    # ── settings/DB methods ───────────────────────────────────────────────────

    def backup_database(self):
        try:
            os.makedirs("backup", exist_ok=True)
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            dst = f"backup/attendance_backup_{ts}.db"
            shutil.copy2("database/attendance.db", dst)
            write_audit_log('DB_BACKUP', dst)
            messagebox.showinfo("Backup", f"✅ Backup saved:\n{os.path.abspath(dst)}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def verify_database(self):
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute("SELECT COUNT(*) FROM attendance")
            total = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(DISTINCT emp_id) FROM attendance")
            emps = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(DISTINCT date) FROM attendance")
            days = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM attendance WHERE is_late=1")
            lates = cursor.fetchone()[0]
            cursor.close(); db.close()
            messagebox.showinfo("Verification",
                                f"✅ Database healthy\n\n"
                                f"📊 Total records: {total}\n"
                                f"👥 Unique employees: {emps}\n"
                                f"📅 Days with records: {days}\n"
                                f"⏰ Late arrivals: {lates}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def apply_theme(self, theme_name):
        set_setting('theme', theme_name)
        messagebox.showinfo("Theme Changed",
                            f"Theme set to '{theme_name}'.\nRestart the app to apply fully.")

    def change_admin_password(self):
        current = simpledialog.askstring("Password", "Current password:", show='*', parent=self.root)
        if current != get_setting('admin_password', 'admin123'):
            messagebox.showerror("Error", "Incorrect current password!")
            return
        new_pwd = simpledialog.askstring("Password", "New password:", show='*', parent=self.root)
        if not new_pwd:
            return
        confirm = simpledialog.askstring("Password", "Confirm new password:", show='*', parent=self.root)
        if new_pwd != confirm:
            messagebox.showerror("Error", "Passwords don't match!")
            return
        set_setting('admin_password', new_pwd)
        write_audit_log('PASSWORD_CHANGED', 'admin_password')
        messagebox.showinfo("Done", "✅ Password changed successfully!")

    def set_work_start_time(self):
        current = get_setting('work_start_time', '09:00')
        new_time = simpledialog.askstring("Work Start Time",
                                          "Enter work start time (HH:MM):",
                                          initialvalue=current, parent=self.root)
        if new_time:
            import re
            if re.match(r'^\d{2}:\d{2}$', new_time):
                set_setting('work_start_time', new_time)
                messagebox.showinfo("Saved", f"Work start time set to {new_time}")
            else:
                messagebox.showerror("Error", "Invalid format. Use HH:MM (e.g. 09:00)")


# ── entry point ────────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    app = AttendanceSystemGUI(root)

    def on_closing():
        if app.camera_running:
            app.stop_camera()
        if app.registration_window:
            app.registration_window.close_window()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
