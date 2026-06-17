import tkinter as tk
from tkinter import ttk
from datetime import datetime
import os
import platform

# ── base ───────────────────────────────────────────────────────────────────────

class BaseTab:
    def __init__(self, gui):
        self.gui = gui
        self.colors = gui.colors

    def _make_frame(self, parent, header_color, header_text):
        """Utility: bordered card with a coloured header label."""
        frame = tk.Frame(parent, bg=self.colors['card'], relief='solid', bd=1)
        hdr = tk.Frame(frame, bg=header_color, height=40)
        hdr.pack(fill='x')
        hdr.pack_propagate(False)
        tk.Label(hdr, text=header_text, font=("Segoe UI", 14, "bold"),
                 bg=header_color, fg='white').pack(pady=8)
        return frame

    def _btn(self, parent, text, cmd, bg, **kw):
        defaults = dict(fg='white', font=("Segoe UI", 12, "bold"),
                        padx=20, pady=10, relief='flat', cursor='hand2')
        defaults.update(kw)
        return tk.Button(parent, text=text, command=cmd, bg=bg, **defaults)

# ══════════════════════════════════════════════════════════════════════════════
# CAMERA TAB
# ══════════════════════════════════════════════════════════════════════════════

class CameraTab(BaseTab):
    def create(self):
        c = self.colors
        camera_frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(camera_frame, text="📹 Live Attendance")

        main = tk.Frame(camera_frame, bg=c['card'])
        main.pack(fill='both', expand=True, padx=15, pady=15)

        # ── left: camera ──────────────────────────────────────────────────────
        left = tk.Frame(main, bg=c['card'])
        left.pack(side='left', fill='both', expand=True, padx=(0, 10))

        # control bar
        ctrl = self._make_frame(left, c['primary'], "🎮 Camera Controls")
        ctrl.pack(fill='x', pady=(0, 12))
        btn_row = tk.Frame(ctrl, bg=c['card'])
        btn_row.pack(fill='x', padx=20, pady=12)

        self.gui.start_btn = self._btn(btn_row, "▶️ Start", self.gui.start_camera, c['secondary'])
        self.gui.start_btn.pack(side='left', padx=(0, 10))

        self.gui.stop_btn = self._btn(btn_row, "⏹️ Stop", self.gui.stop_camera, c['danger'],
                                      state='disabled')
        self.gui.stop_btn.pack(side='left', padx=(0, 10))

        # camera switcher
        self._build_camera_switcher(btn_row)

        # toggles row
        toggle_row = tk.Frame(ctrl, bg=c['card'])
        toggle_row.pack(fill='x', padx=20, pady=(0, 10))
        self._build_toggles(toggle_row)

        # status labels
        status_row = tk.Frame(ctrl, bg=c['card'])
        status_row.pack(fill='x', padx=20, pady=(0, 10))
        self.gui.status_label = tk.Label(status_row, text="📷 Camera: Stopped",
                                         font=("Segoe UI", 11, "bold"),
                                         bg=c['card'], fg=c['danger'])
        self.gui.status_label.pack(anchor='w')
        self.gui.recognition_label = tk.Label(status_row, text="👤 No face detected",
                                              font=("Segoe UI", 11),
                                              bg=c['card'], fg=c['gray'])
        self.gui.recognition_label.pack(anchor='w')

        # camera feed
        feed_frame = tk.Frame(left, bg=c['dark'], relief='solid', bd=2)
        feed_frame.pack(fill='both', expand=True)
        self.gui.camera_label = tk.Label(feed_frame,
                                          text="📹 Camera feed will appear here\n\nClick ▶️ Start to begin",
                                          bg=c['dark'], fg=c['light'],
                                          font=("Segoe UI", 16), justify='center')
        self.gui.camera_label.pack(fill='both', expand=True, padx=5, pady=5)

        # ── right: today's attendance ─────────────────────────────────────────
        right = tk.Frame(main, bg=c['card'], width=340)
        right.pack(side='right', fill='y', padx=(10, 0))
        right.pack_propagate(False)

        today = self._make_frame(right, c['info'], "📊 Today's Attendance")
        today.pack(fill='both', expand=True)
        inner = tk.Frame(today, bg=c['card'])
        inner.pack(fill='both', expand=True, padx=12, pady=12)

        sf = tk.Frame(inner, bg=c['card'])
        sf.pack(fill='both', expand=True)
        self.gui.today_listbox = tk.Listbox(sf, font=("Segoe UI", 11),
                                            bg=c['light'], fg=c['text'],
                                            selectbackground=c['primary'],
                                            selectforeground='white',
                                            relief='flat', bd=0,
                                            highlightthickness=1,
                                            highlightcolor=c['primary'])
        sb = ttk.Scrollbar(sf, orient='vertical', command=self.gui.today_listbox.yview)
        self.gui.today_listbox.configure(yscrollcommand=sb.set)
        self.gui.today_listbox.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')

        self.gui.refresh_today_attendance()

    def _build_camera_switcher(self, parent):
        c = self.colors
        cameras = self.gui.available_cameras
        if len(cameras) <= 1:
            return
        tk.Label(parent, text="🎥 Cam:", font=("Segoe UI", 10, "bold"),
                 bg=c['card'], fg=c['text']).pack(side='left', padx=(10, 4))
        cam_var = tk.IntVar(value=self.gui.current_camera_index)
        for idx in cameras:
            rb = tk.Radiobutton(parent, text=str(idx), variable=cam_var, value=idx,
                                command=lambda i=idx: self.gui.switch_camera(i),
                                font=("Segoe UI", 10), bg=c['card'], fg=c['text'],
                                selectcolor=c['primary'], cursor='hand2')
            rb.pack(side='left', padx=2)

    def _build_toggles(self, parent):
        c = self.colors
        self.gui.liveness_var = tk.BooleanVar(value=True)
        tk.Checkbutton(parent, text="👁️ Liveness",
                       variable=self.gui.liveness_var,
                       command=self.gui.toggle_liveness,
                       font=("Segoe UI", 10, "bold"),
                       bg=c['card'], fg=c['text'],
                       selectcolor=c['secondary'], cursor='hand2').pack(side='left', padx=(0, 12))

        self.gui.emotion_var = tk.BooleanVar(value=self.gui.emotion_enabled)
        tk.Checkbutton(parent, text="😊 Emotion",
                       variable=self.gui.emotion_var,
                       command=self.gui.toggle_emotion,
                       font=("Segoe UI", 10, "bold"),
                       bg=c['card'], fg=c['text'],
                       selectcolor=c['secondary'], cursor='hand2').pack(side='left', padx=(0, 12))

        self.gui.voice_var = tk.BooleanVar(value=self.gui.voice_enabled)
        tk.Checkbutton(parent, text="🔊 Voice",
                       variable=self.gui.voice_var,
                       command=self.gui.toggle_voice,
                       font=("Segoe UI", 10, "bold"),
                       bg=c['card'], fg=c['text'],
                       selectcolor=c['secondary'], cursor='hand2').pack(side='left')



# ══════════════════════════════════════════════════════════════════════════════
# ATTENDANCE TAB
# ══════════════════════════════════════════════════════════════════════════════

class AttendanceTab(BaseTab):
    def create(self):
        c = self.colors
        frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(frame, text="📋 Attendance Records")

        main = tk.Frame(frame, bg=c['card'])
        main.pack(fill='both', expand=True, padx=15, pady=15)

        # control row
        ctrl = self._make_frame(main, c['primary'], "🎮 Attendance Controls")
        ctrl.pack(fill='x', pady=(0, 12))
        row = tk.Frame(ctrl, bg=c['card'])
        row.pack(fill='x', padx=20, pady=12)

        self._btn(row, "🔄 Refresh", self.gui.force_refresh_attendance, c['secondary']).pack(side='left', padx=(0, 10))
        self._btn(row, "🗑️ Clear Display", self.gui.clear_attendance_display, c['warning']).pack(side='left', padx=(0, 10))
        self._btn(row, "🗑️ Clear All Records", self.gui.clear_all_attendance_records, c['danger']).pack(side='left', padx=(0, 10))
        self._btn(row, "📤 Export CSV/Excel", self.gui.export_all_data, c['info']).pack(side='left')

        self.gui.records_count_label = tk.Label(row, text="📈 Total Records: 0",
                                                font=("Segoe UI", 12, "bold"),
                                                bg=c['card'], fg=c['info'])
        self.gui.records_count_label.pack(side='right', padx=20)

        # table
        tbl = self._make_frame(main, c['dark'], "📊 Attendance Database")
        tbl.pack(fill='both', expand=True)
        inner = tk.Frame(tbl, bg=c['card'])
        inner.pack(fill='both', expand=True, padx=15, pady=15)

        columns = ('Employee ID', 'Date', 'Time', 'Status', 'Emotion', 'Late?')
        self.gui.attendance_tree = ttk.Treeview(inner, columns=columns, show='headings', height=20)
        widths = {'Employee ID': 200, 'Date': 140, 'Time': 120,
                  'Status': 100, 'Emotion': 120, 'Late?': 80}
        for col in columns:
            self.gui.attendance_tree.heading(col, text=col)
            self.gui.attendance_tree.column(col, width=widths.get(col, 120), anchor='center')

        sb = ttk.Scrollbar(inner, orient='vertical', command=self.gui.attendance_tree.yview)
        self.gui.attendance_tree.configure(yscrollcommand=sb.set)
        self.gui.attendance_tree.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')

        self.gui.show_all_attendance()



# ══════════════════════════════════════════════════════════════════════════════
# EMPLOYEE TAB
# ══════════════════════════════════════════════════════════════════════════════

class EmployeeTab(BaseTab):
    def create(self):
        c = self.colors
        frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(frame, text="👥 Employees")

        main = tk.Frame(frame, bg=c['card'])
        main.pack(fill='both', expand=True, padx=15, pady=15)

        # list
        lst = self._make_frame(main, c['success'], "👥 Registered Employees")
        lst.pack(fill='both', expand=True, pady=(0, 12))
        inner = tk.Frame(lst, bg=c['card'])
        inner.pack(fill='both', expand=True, padx=12, pady=12)
        sf = tk.Frame(inner, bg=c['card'])
        sf.pack(fill='both', expand=True)
        self.gui.employee_listbox = tk.Listbox(sf, font=("Segoe UI", 12),
                                               bg=c['light'], fg=c['text'],
                                               selectbackground=c['success'],
                                               selectforeground='white',
                                               relief='flat', bd=0)
        sb = ttk.Scrollbar(sf, orient='vertical', command=self.gui.employee_listbox.yview)
        self.gui.employee_listbox.configure(yscrollcommand=sb.set)
        self.gui.employee_listbox.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')

        # buttons
        btns = self._make_frame(main, c['info'], "⚙️ Management")
        btns.pack(fill='x')
        row1 = tk.Frame(btns, bg=c['card'])
        row1.pack(fill='x', padx=20, pady=(10, 5))
        self._btn(row1, "➕ Register New Employee",
                  self.gui.open_registration_window, c['warning']).pack(fill='x')
        row2 = tk.Frame(btns, bg=c['card'])
        row2.pack(fill='x', padx=20, pady=(0, 12))
        self._btn(row2, "🔄 Refresh", self.gui.refresh_employee_list, c['secondary']).pack(side='left', padx=(0, 10))
        self._btn(row2, "🧠 Generate Encodings", self.gui.generate_encodings, c['primary']).pack(side='left', padx=(0, 10))
        self._btn(row2, "🗑️ Delete Selected", self.gui.delete_selected_employee, c['danger']).pack(side='left')

        self.gui.emp_count_label = tk.Label(btns, text="👤 Total Employees: 0",
                                            font=("Segoe UI", 11, "bold"),
                                            bg=c['card'], fg=c['success'])
        self.gui.emp_count_label.pack(pady=(0, 8))

        self.gui.refresh_employee_list()



# ══════════════════════════════════════════════════════════════════════════════
# ANALYTICS TAB
# ══════════════════════════════════════════════════════════════════════════════

class AnalyticsTab(BaseTab):
    def create(self):
        c = self.colors
        frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(frame, text="📊 Analytics")

        main = tk.Frame(frame, bg=c['card'])
        main.pack(fill='both', expand=True, padx=15, pady=15)

        # refresh button
        top_bar = tk.Frame(main, bg=c['card'])
        top_bar.pack(fill='x', pady=(0, 12))
        tk.Button(top_bar, text="🔄 Refresh Analytics",
                  command=lambda: self._load_analytics(stats_frame),
                  bg=c['primary'], fg='white',
                  font=("Segoe UI", 12, "bold"), padx=20, pady=8,
                  relief='flat', cursor='hand2').pack(side='left')

        # stats cards row
        stats_frame = tk.Frame(main, bg=c['card'])
        stats_frame.pack(fill='x', pady=(0, 15))

        # attendance table (most absent)
        tables_row = tk.Frame(main, bg=c['card'])
        tables_row.pack(fill='both', expand=True)

        # left: per-employee summary
        left = self._make_frame(tables_row, c['primary'], "👥 Per-Employee Summary")
        left.pack(side='left', fill='both', expand=True, padx=(0, 8))
        emp_inner = tk.Frame(left, bg=c['card'])
        emp_inner.pack(fill='both', expand=True, padx=10, pady=10)
        emp_cols = ('Employee', 'Days Present', 'Late Arrivals', 'Last Seen')
        self._emp_tree = ttk.Treeview(emp_inner, columns=emp_cols, show='headings', height=15)
        for col in emp_cols:
            self._emp_tree.heading(col, text=col)
            self._emp_tree.column(col, width=130, anchor='center')
        emp_sb = ttk.Scrollbar(emp_inner, orient='vertical', command=self._emp_tree.yview)
        self._emp_tree.configure(yscrollcommand=emp_sb.set)
        self._emp_tree.pack(side='left', fill='both', expand=True)
        emp_sb.pack(side='right', fill='y')

        # right: daily trend
        right = self._make_frame(tables_row, c['info'], "📅 Daily Trend (last 14 days)")
        right.pack(side='right', fill='both', expand=True, padx=(8, 0))
        day_inner = tk.Frame(right, bg=c['card'])
        day_inner.pack(fill='both', expand=True, padx=10, pady=10)
        day_cols = ('Date', 'Present', 'Late', 'Absent*')
        self._day_tree = ttk.Treeview(day_inner, columns=day_cols, show='headings', height=15)
        for col in day_cols:
            self._day_tree.heading(col, text=col)
            self._day_tree.column(col, width=90, anchor='center')
        day_sb = ttk.Scrollbar(day_inner, orient='vertical', command=self._day_tree.yview)
        self._day_tree.configure(yscrollcommand=day_sb.set)
        self._day_tree.pack(side='left', fill='both', expand=True)
        day_sb.pack(side='right', fill='y')

        tk.Label(main, text="* Absent = registered employees not present that day",
                 font=("Segoe UI", 9), bg=c['card'], fg=c['subtext']).pack(anchor='w', pady=(4, 0))

        self._stats_frame_ref = stats_frame
        self._load_analytics(stats_frame)

    def _load_analytics(self, stats_frame):
        from database import get_db
        import os
        c = self.colors

        # clear
        for w in stats_frame.winfo_children():
            w.destroy()
        for row in self._emp_tree.get_children():
            self._emp_tree.delete(row)
        for row in self._day_tree.get_children():
            self._day_tree.delete(row)

        try:
            db = get_db()
            cursor = db.cursor()

            # total records
            cursor.execute("SELECT COUNT(*) FROM attendance")
            total = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(DISTINCT emp_id) FROM attendance")
            unique_emp = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM attendance WHERE is_late=1")
            late_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM attendance WHERE date=?",
                           (datetime.now().date().strftime('%Y-%m-%d'),))
            today_count = cursor.fetchone()[0]

            cards = [
                ("📊 Total Records", total, c['primary']),
                ("👥 Unique Employees", unique_emp, c['success']),
                ("⏰ Late Arrivals", late_count, c['warning']),
                ("📅 Present Today", today_count, c['info']),
            ]
            for label, val, bg in cards:
                card = tk.Frame(stats_frame, bg=bg, relief='flat')
                card.pack(side='left', fill='both', expand=True, padx=6, pady=4)
                tk.Label(card, text=str(val), font=("Segoe UI", 28, "bold"),
                         bg=bg, fg='white').pack(pady=(12, 2))
                tk.Label(card, text=label, font=("Segoe UI", 10, "bold"),
                         bg=bg, fg='white').pack(pady=(0, 12))

            # per-employee
            cursor.execute("""
                SELECT emp_id,
                       COUNT(*) as days,
                       SUM(is_late) as lates,
                       MAX(date) as last_seen
                FROM attendance
                GROUP BY emp_id
                ORDER BY days DESC
            """)
            for row in cursor.fetchall():
                self._emp_tree.insert('', 'end', values=row)

            # daily trend (last 14 days)
            total_registered = 0
            if os.path.exists("dataset"):
                total_registered = len([f for f in os.listdir("dataset")
                                        if os.path.isdir(os.path.join("dataset", f))])

            cursor.execute("""
                SELECT date, COUNT(*) as present, SUM(is_late) as late
                FROM attendance
                GROUP BY date
                ORDER BY date DESC
                LIMIT 14
            """)
            for row in cursor.fetchall():
                absent = max(0, total_registered - row[1])
                self._day_tree.insert('', 'end',
                                      values=(row[0], row[1], int(row[2] or 0), absent))

            cursor.close(); db.close()

        except Exception as e:
            tk.Label(stats_frame, text=f"Error loading analytics: {e}",
                     bg=c['card'], fg=c['danger'],
                     font=("Segoe UI", 11)).pack(pady=20)



# ══════════════════════════════════════════════════════════════════════════════
# AUDIT LOG TAB
# ══════════════════════════════════════════════════════════════════════════════

class AuditTab(BaseTab):
    def create(self):
        c = self.colors
        frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(frame, text="🔍 Audit Logs")

        main = tk.Frame(frame, bg=c['card'])
        main.pack(fill='both', expand=True, padx=15, pady=15)

        # top bar
        top = tk.Frame(main, bg=c['card'])
        top.pack(fill='x', pady=(0, 12))
        tk.Button(top, text="🔄 Refresh", command=self._load_audit,
                  bg=c['primary'], fg='white', font=("Segoe UI", 12, "bold"),
                  padx=20, pady=8, relief='flat', cursor='hand2').pack(side='left', padx=(0, 10))
        tk.Button(top, text="🗑️ Clear Logs", command=self._clear_logs,
                  bg=c['danger'], fg='white', font=("Segoe UI", 12, "bold"),
                  padx=20, pady=8, relief='flat', cursor='hand2').pack(side='left', padx=(0, 20))

        # spoof attempts section
        spoof_lbl = tk.Label(top, text="", font=("Segoe UI", 11, "bold"),
                             bg=c['card'], fg=c['warning'])
        spoof_lbl.pack(side='right', padx=10)
        self._spoof_lbl = spoof_lbl

        # audit table
        tbl = self._make_frame(main, c['dark'], "🔍 System Audit Log")
        tbl.pack(fill='both', expand=True)
        inner = tk.Frame(tbl, bg=c['card'])
        inner.pack(fill='both', expand=True, padx=12, pady=12)

        cols = ('Timestamp', 'Action', 'Target', 'Performed By', 'Details')
        self._audit_tree = ttk.Treeview(inner, columns=cols, show='headings', height=22)
        widths = {'Timestamp': 160, 'Action': 160, 'Target': 160,
                  'Performed By': 110, 'Details': 280}
        for col in cols:
            self._audit_tree.heading(col, text=col)
            self._audit_tree.column(col, width=widths.get(col, 130), anchor='w')
        sb = ttk.Scrollbar(inner, orient='vertical', command=self._audit_tree.yview)
        self._audit_tree.configure(yscrollcommand=sb.set)
        self._audit_tree.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')

        self._load_audit()

    def _load_audit(self):
        from database import get_db
        for row in self._audit_tree.get_children():
            self._audit_tree.delete(row)
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "SELECT timestamp, action, target, performed_by, details "
                "FROM audit_log ORDER BY timestamp DESC LIMIT 500"
            )
            for row in cursor.fetchall():
                self._audit_tree.insert('', 'end', values=row)

            cursor.execute("SELECT COUNT(*) FROM spoof_attempts")
            spoof_count = cursor.fetchone()[0]
            self._spoof_lbl.config(text=f"🚨 Spoof attempts logged: {spoof_count}")
            cursor.close(); db.close()
        except Exception as e:
            print(f"Audit load error: {e}")

    def _clear_logs(self):
        from tkinter import messagebox
        from database import get_db, write_audit_log
        if not messagebox.askyesno("Confirm", "Clear all audit logs?", icon='warning'):
            return
        db = get_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM audit_log")
        db.commit()
        cursor.close(); db.close()
        write_audit_log('CLEAR_AUDIT_LOG', 'audit_log')
        self._load_audit()



# ══════════════════════════════════════════════════════════════════════════════
# SETTINGS TAB
# ══════════════════════════════════════════════════════════════════════════════

class SettingsTab(BaseTab):
    def create(self):
        c = self.colors
        frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(frame, text="⚙️ Settings")

        # scrollable canvas so it never clips
        canvas = tk.Canvas(frame, bg=c['bg'], highlightthickness=0)
        vsb = ttk.Scrollbar(frame, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)

        inner = tk.Frame(canvas, bg=c['bg'])
        win_id = canvas.create_window((0, 0), window=inner, anchor='nw')

        def _on_configure(e):
            canvas.configure(scrollregion=canvas.bbox('all'))
            canvas.itemconfig(win_id, width=canvas.winfo_width())

        inner.bind('<Configure>', _on_configure)
        canvas.bind('<Configure>', _on_configure)

        pad = dict(padx=20, pady=15)

        # ── Security ─────────────────────────────────────────────────────────
        sec = self._make_frame(inner, c['danger'], "🔐 Security")
        sec.pack(fill='x', **pad)
        sec_row = tk.Frame(sec, bg=c['card'])
        sec_row.pack(fill='x', padx=20, pady=12)
        self._btn(sec_row, "🔑 Change Admin Password",
                  self.gui.change_admin_password, c['danger']).pack(side='left', padx=(0, 10))
        self._btn(sec_row, "⏰ Set Work Start Time",
                  self.gui.set_work_start_time, c['warning']).pack(side='left')
        from database import get_setting
        tk.Label(sec, text=f"Current work start: {get_setting('work_start_time','09:00')}",
                 font=("Segoe UI", 10), bg=c['card'], fg=c['subtext']).pack(
                     anchor='w', padx=20, pady=(0, 10))

        # ── Theme ────────────────────────────────────────────────────────────
        thm = self._make_frame(inner, c['primary'], "🎨 Appearance / Theme")
        thm.pack(fill='x', **pad)
        thm_row = tk.Frame(thm, bg=c['card'])
        thm_row.pack(fill='x', padx=20, pady=12)
        self._btn(thm_row, "☀️ Light Mode",
                  lambda: self.gui.apply_theme('light'), c['warning']).pack(side='left', padx=(0, 10))
        self._btn(thm_row, "🌙 Dark Mode",
                  lambda: self.gui.apply_theme('dark'), c['dark']).pack(side='left')
        tk.Label(thm, text="Theme change takes effect after restart.",
                 font=("Segoe UI", 10), bg=c['card'], fg=c['subtext']).pack(
                     anchor='w', padx=20, pady=(0, 10))

        # ── Database ─────────────────────────────────────────────────────────
        db_sec = self._make_frame(inner, c['info'], "🗄️ Database")
        db_sec.pack(fill='x', **pad)
        db_row = tk.Frame(db_sec, bg=c['card'])
        db_row.pack(fill='x', padx=20, pady=12)
        self._btn(db_row, "💾 Backup DB", self.gui.backup_database, c['primary']).pack(side='left', padx=(0, 10))
        self._btn(db_row, "🔍 Verify DB", self.gui.verify_database, c['secondary']).pack(side='left', padx=(0, 10))
        self._btn(db_row, "📤 Export CSV/Excel", self.gui.export_all_data, c['info']).pack(side='left')

        # DB status card
        db_info = tk.Frame(db_sec, bg=c['light'], relief='solid', bd=1)
        db_info.pack(fill='x', padx=20, pady=(0, 12))
        try:
            db_path = "database/attendance.db"
            size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
            size_txt = f"{size/1024:.1f} KB"
            mod = datetime.fromtimestamp(os.path.getmtime(db_path)).strftime('%Y-%m-%d %H:%M') if size else "—"
            status = "✅ Active"
        except Exception:
            size_txt, mod, status = "?", "?", "❌ Error"

        for lbl, val in [("Status", status), ("Size", size_txt), ("Last Modified", mod)]:
            r = tk.Frame(db_info, bg=c['light'])
            r.pack(fill='x', padx=10, pady=2)
            tk.Label(r, text=f"{lbl}:", font=("Segoe UI", 10, "bold"),
                     bg=c['light'], fg=c['text']).pack(side='left')
            tk.Label(r, text=val, font=("Segoe UI", 10),
                     bg=c['light'], fg=c['info']).pack(side='right')

        # ── System Info ──────────────────────────────────────────────────────
        sys_sec = self._make_frame(inner, c['success'], "📊 System Info")
        sys_sec.pack(fill='x', **pad)

        emp_count = 0
        if os.path.exists("dataset"):
            emp_count = len([f for f in os.listdir("dataset")
                             if os.path.isdir(os.path.join("dataset", f))])
        enc_count = len(self.gui.data['encodings']) if self.gui.data else 0

        cameras = self.gui.available_cameras
        cam_txt = ', '.join(str(i) for i in cameras)

        info_items = [
            ("👥 Registered Employees", emp_count, c['success']),
            ("🧠 Face Encodings Loaded", enc_count, c['info']),
            ("🎥 Available Cameras", cam_txt, c['primary']),
            ("😊 Emotion Detection", "Available" if __import__('attendance_gui_clean')._EMOTION_AVAILABLE else "Not installed (pip install deepface)", c['warning']),
            ("🔊 Voice Announcements", "Available" if __import__('attendance_gui_clean')._TTS_AVAILABLE else "Not installed (pip install pyttsx3)", c['warning']),
        ]
        for label, val, color in info_items:
            card = tk.Frame(sys_sec, bg=color)
            card.pack(fill='x', padx=20, pady=3)
            cr = tk.Frame(card, bg=color)
            cr.pack(fill='x', padx=12, pady=8)
            tk.Label(cr, text=f"{label}:", font=("Segoe UI", 11, "bold"),
                     bg=color, fg='white').pack(side='left')
            tk.Label(cr, text=str(val), font=("Segoe UI", 11),
                     bg=color, fg='white').pack(side='right')

        # ── Spoof Snapshots ───────────────────────────────────────────────────
        spoof_sec = self._make_frame(inner, c['danger'], "🚨 Spoof Snapshots")
        spoof_sec.pack(fill='x', **pad)
        spoof_row = tk.Frame(spoof_sec, bg=c['card'])
        spoof_row.pack(fill='x', padx=20, pady=12)

        spoof_dir = 'spoof_snapshots'
        snap_count = len(os.listdir(spoof_dir)) if os.path.exists(spoof_dir) else 0
        tk.Label(spoof_row, text=f"📁 {snap_count} snapshot(s) saved in ./{spoof_dir}/",
                 font=("Segoe UI", 11), bg=c['card'], fg=c['text']).pack(side='left', padx=(0, 20))
        self._btn(spoof_row, "🗑️ Clear Snapshots",
                  lambda: self._clear_spoof_snaps(spoof_dir, spoof_sec),
                  c['danger']).pack(side='left')

    def _clear_spoof_snaps(self, spoof_dir, parent):
        from tkinter import messagebox
        import shutil
        if not messagebox.askyesno("Confirm", "Delete all spoof snapshots?", icon='warning'):
            return
        if os.path.exists(spoof_dir):
            shutil.rmtree(spoof_dir)
            os.makedirs(spoof_dir, exist_ok=True)
        messagebox.showinfo("Done", "Spoof snapshots cleared.")
