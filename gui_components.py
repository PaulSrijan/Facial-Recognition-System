import tkinter as tk
from tkinter import ttk
from datetime import datetime, date
import os
import platform
import sys

class BaseTab:
    """Base class for all tabs"""
    def __init__(self, gui):
        self.gui = gui
        self.colors = gui.colors

class CameraTab(BaseTab):
    """Live Attendance Tab"""
    def create(self):
        camera_frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(camera_frame, text="📹 Live Attendance")
        
        main_layout = tk.Frame(camera_frame, bg=self.colors['white'])
        main_layout.pack(fill='both', expand=True, padx=15, pady=15)
        
        # Left panel - Camera
        left_panel = tk.Frame(main_layout, bg=self.colors['white'])
        left_panel.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        # Camera controls
        control_frame = tk.Frame(left_panel, bg=self.colors['white'], relief='solid', bd=1)
        control_frame.pack(fill='x', pady=(0, 15))
        
        control_header = tk.Frame(control_frame, bg=self.colors['primary'], height=40)
        control_header.pack(fill='x')
        control_header.pack_propagate(False)
        
        tk.Label(control_header, text="🎮 Camera Controls", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['primary'], fg=self.colors['white']).pack(pady=8)
        
        btn_container = tk.Frame(control_frame, bg=self.colors['white'])
        btn_container.pack(fill='x', padx=20, pady=15)
        
        self.gui.start_btn = tk.Button(btn_container, text="▶️ Start Camera", 
                                      command=self.gui.start_camera, 
                                      bg=self.colors['secondary'], fg=self.colors['white'],
                                      font=("Segoe UI", 12, "bold"), 
                                      padx=25, pady=12, relief='flat',
                                      cursor='hand2', activebackground=self.colors['success'])
        self.gui.start_btn.pack(side='left', padx=(0, 15))
        
        self.gui.stop_btn = tk.Button(btn_container, text="⏹️ Stop Camera", 
                                     command=self.gui.stop_camera, 
                                     bg=self.colors['danger'], fg=self.colors['white'],
                                     font=("Segoe UI", 12, "bold"), 
                                     padx=25, pady=12, relief='flat',
                                     cursor='hand2', state='disabled',
                                     activebackground='#c0392b')
        self.gui.stop_btn.pack(side='left', padx=(0, 15))
        
        # Liveness detection toggle
        self.gui.liveness_var = tk.BooleanVar(value=True)
        liveness_check = tk.Checkbutton(btn_container, text="👁️ Liveness Detection", 
                                       variable=self.gui.liveness_var,
                                       command=self.gui.toggle_liveness,
                                       font=("Segoe UI", 10, "bold"),
                                       bg=self.colors['white'], fg=self.colors['dark'],
                                       selectcolor=self.colors['secondary'],
                                       activebackground=self.colors['white'],
                                       cursor='hand2')
        liveness_check.pack(side='left', padx=(0, 15))
        
        # Status container
        status_container = tk.Frame(btn_container, bg=self.colors['white'])
        status_container.pack(side='right', fill='x', expand=True)
        
        self.gui.status_label = tk.Label(status_container, text="📷 Camera: Stopped", 
                                        font=("Segoe UI", 11, "bold"), 
                                        bg=self.colors['white'], fg=self.colors['danger'])
        self.gui.status_label.pack(anchor='e', pady=(0, 5))
        
        self.gui.recognition_label = tk.Label(status_container, text="👤 No face detected", 
                                             font=("Segoe UI", 11), 
                                             bg=self.colors['white'], fg=self.colors['gray'])
        self.gui.recognition_label.pack(anchor='e')
        
        # Camera display
        camera_container = tk.Frame(left_panel, bg=self.colors['dark'], relief='solid', bd=2)
        camera_container.pack(fill='both', expand=True)
        
        self.gui.camera_label = tk.Label(camera_container, 
                                        text="📹 Camera feed will appear here\n\nClick 'Start Camera' to begin", 
                                        bg=self.colors['dark'], fg=self.colors['light'], 
                                        font=("Segoe UI", 16), justify='center')
        self.gui.camera_label.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Right panel - Today's attendance
        right_panel = tk.Frame(main_layout, bg=self.colors['white'], width=350)
        right_panel.pack(side='right', fill='y', padx=(10, 0))
        right_panel.pack_propagate(False)
        
        today_frame = tk.Frame(right_panel, bg=self.colors['white'], relief='solid', bd=1)
        today_frame.pack(fill='both', expand=True)
        
        attendance_header = tk.Frame(today_frame, bg=self.colors['info'], height=40)
        attendance_header.pack(fill='x')
        attendance_header.pack_propagate(False)
        
        tk.Label(attendance_header, text="📊 Today's Attendance", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['info'], fg=self.colors['white']).pack(pady=8)
        
        list_container = tk.Frame(today_frame, bg=self.colors['white'])
        list_container.pack(fill='both', expand=True, padx=15, pady=15)
        
        scroll_frame = tk.Frame(list_container, bg=self.colors['white'])
        scroll_frame.pack(fill='both', expand=True)
        
        self.gui.today_listbox = tk.Listbox(scroll_frame, 
                                           font=("Segoe UI", 11),
                                           bg=self.colors['light'],
                                           fg=self.colors['dark'],
                                           selectbackground=self.colors['primary'],
                                           selectforeground=self.colors['white'],
                                           relief='flat', bd=0,
                                           highlightthickness=1,
                                           highlightcolor=self.colors['primary'])
        
        scrollbar_today = ttk.Scrollbar(scroll_frame, orient='vertical', command=self.gui.today_listbox.yview)
        self.gui.today_listbox.configure(yscrollcommand=scrollbar_today.set)
        
        self.gui.today_listbox.pack(side='left', fill='both', expand=True)
        scrollbar_today.pack(side='right', fill='y')
        
        self.gui.refresh_today_attendance()



class AttendanceTab(BaseTab):
    """Attendance Records Tab"""
    def create(self):
        attendance_frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(attendance_frame, text="📋 Attendance Records")
        
        main_container = tk.Frame(attendance_frame, bg=self.colors['white'])
        main_container.pack(fill='both', expand=True, padx=15, pady=15)
        
        # Control buttons
        controls_frame = tk.Frame(main_container, bg=self.colors['white'], relief='solid', bd=1)
        controls_frame.pack(fill='x', pady=(0, 15))
        
        controls_header = tk.Frame(controls_frame, bg=self.colors['primary'], height=40)
        controls_header.pack(fill='x')
        controls_header.pack_propagate(False)
        
        tk.Label(controls_header, text="🎮 Attendance Controls", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['primary'], fg=self.colors['white']).pack(pady=8)
        
        controls_container = tk.Frame(controls_frame, bg=self.colors['white'])
        controls_container.pack(fill='x', padx=20, pady=15)
        
        refresh_btn = tk.Button(controls_container, text="🔄 Refresh Records", 
                               command=self.gui.force_refresh_attendance,
                               bg=self.colors['secondary'], fg=self.colors['white'], 
                               font=("Segoe UI", 12, "bold"), padx=40, pady=12,
                               relief='flat', cursor='hand2',
                               activebackground='#27ae60')
        refresh_btn.pack(side='left', padx=(0, 20))
        
        clear_btn = tk.Button(controls_container, text="🗑️ Clear Display", 
                             command=self.gui.clear_attendance_display,
                             bg=self.colors['warning'], fg=self.colors['white'], 
                             font=("Segoe UI", 12, "bold"), padx=40, pady=12,
                             relief='flat', cursor='hand2',
                             activebackground='#e67e22')
        clear_btn.pack(side='left', padx=(0, 15))
        
        # Clear all records button (deletes from database)
        clear_all_btn = tk.Button(controls_container, text="🗑️ Clear All Records", 
                                 command=self.gui.clear_all_attendance_records,
                                 bg=self.colors['danger'], fg=self.colors['white'], 
                                 font=("Segoe UI", 12, "bold"), padx=40, pady=12,
                                 relief='flat', cursor='hand2',
                                 activebackground='#c0392b')
        clear_all_btn.pack(side='left')
        
        self.gui.records_count_label = tk.Label(controls_container, text="📈 Total Records: 0", 
                                               font=("Segoe UI", 12, "bold"), 
                                               bg=self.colors['white'], fg=self.colors['info'])
        self.gui.records_count_label.pack(side='right', padx=20)
        
        # Table
        table_container = tk.Frame(main_container, bg=self.colors['white'], relief='solid', bd=1)
        table_container.pack(fill='both', expand=True)
        
        table_header = tk.Frame(table_container, bg=self.colors['dark'], height=40)
        table_header.pack(fill='x')
        table_header.pack_propagate(False)
        
        tk.Label(table_header, text="📊 Attendance Database", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['dark'], fg=self.colors['white']).pack(pady=8)
        
        tree_container = tk.Frame(table_container, bg=self.colors['white'])
        tree_container.pack(fill='both', expand=True, padx=15, pady=15)
        
        columns = ('Employee ID', 'Date', 'Time', 'Status')
        self.gui.attendance_tree = ttk.Treeview(tree_container, columns=columns, show='headings', height=20)
        
        column_widths = {'Employee ID': 250, 'Date': 180, 'Time': 150, 'Status': 120}
        for col in columns:
            self.gui.attendance_tree.heading(col, text=f"📋 {col}")
            self.gui.attendance_tree.column(col, width=column_widths.get(col, 150), anchor='center')
        
        scrollbar = ttk.Scrollbar(tree_container, orient='vertical', command=self.gui.attendance_tree.yview)
        self.gui.attendance_tree.configure(yscrollcommand=scrollbar.set)
        
        self.gui.attendance_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Load initial data
        self.gui.show_all_attendance()

class EmployeeTab(BaseTab):
    """Employee Management Tab"""
    def create(self):
        employee_frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(employee_frame, text="👥 Employee Management")
        
        main_container = tk.Frame(employee_frame, bg=self.colors['white'])
        main_container.pack(fill='both', expand=True, padx=15, pady=15)
        
        # Employee list
        list_frame = tk.Frame(main_container, bg=self.colors['white'], relief='solid', bd=1)
        list_frame.pack(fill='both', expand=True, pady=(0, 15))
        
        list_header = tk.Frame(list_frame, bg=self.colors['success'], height=40)
        list_header.pack(fill='x')
        list_header.pack_propagate(False)
        
        tk.Label(list_header, text="👥 Registered Employees", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['success'], fg=self.colors['white']).pack(pady=8)
        
        emp_container = tk.Frame(list_frame, bg=self.colors['white'])
        emp_container.pack(fill='both', expand=True, padx=15, pady=15)
        
        list_scroll_frame = tk.Frame(emp_container, bg=self.colors['white'])
        list_scroll_frame.pack(fill='both', expand=True)
        
        self.gui.employee_listbox = tk.Listbox(list_scroll_frame, 
                                              font=("Segoe UI", 12),
                                              bg=self.colors['light'],
                                              fg=self.colors['dark'],
                                              selectbackground=self.colors['success'],
                                              selectforeground=self.colors['white'],
                                              relief='flat', bd=0,
                                              highlightthickness=1,
                                              highlightcolor=self.colors['success'])
        
        emp_scrollbar = ttk.Scrollbar(list_scroll_frame, orient='vertical', command=self.gui.employee_listbox.yview)
        self.gui.employee_listbox.configure(yscrollcommand=emp_scrollbar.set)
        
        self.gui.employee_listbox.pack(side='left', fill='both', expand=True)
        emp_scrollbar.pack(side='right', fill='y')
        
        # Buttons
        btn_frame = tk.Frame(main_container, bg=self.colors['white'], relief='solid', bd=1)
        btn_frame.pack(fill='x')
        
        btn_header = tk.Frame(btn_frame, bg=self.colors['info'], height=40)
        btn_header.pack(fill='x')
        btn_header.pack_propagate(False)
        
        tk.Label(btn_header, text="⚙️ Management Tools", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['info'], fg=self.colors['white']).pack(pady=8)
        
        button_container = tk.Frame(btn_frame, bg=self.colors['white'])
        button_container.pack(fill='x', padx=20, pady=15)
        
        # First row of buttons
        top_btn_frame = tk.Frame(button_container, bg=self.colors['white'])
        top_btn_frame.pack(fill='x', pady=(0, 10))
        
        register_new_btn = tk.Button(top_btn_frame, text="➕ Register New Employee", 
                                    command=self.gui.open_registration_window,
                                    bg=self.colors['warning'], fg=self.colors['white'], 
                                    font=("Segoe UI", 14, "bold"), padx=30, pady=12,
                                    relief='flat', cursor='hand2',
                                    activebackground='#e67e22')
        register_new_btn.pack(fill='x')
        
        # Second row of buttons
        bottom_btn_frame = tk.Frame(button_container, bg=self.colors['white'])
        bottom_btn_frame.pack(fill='x')
        
        refresh_emp_btn = tk.Button(bottom_btn_frame, text="🔄 Refresh List", 
                                   command=self.gui.refresh_employee_list,
                                   bg=self.colors['secondary'], fg=self.colors['white'], 
                                   font=("Segoe UI", 12, "bold"), padx=25, pady=10,
                                   relief='flat', cursor='hand2',
                                   activebackground=self.colors['success'])
        refresh_emp_btn.pack(side='left', padx=(0, 15))
        
        generate_enc_btn = tk.Button(bottom_btn_frame, text="🧠 Generate Encodings", 
                                    command=self.gui.generate_encodings,
                                    bg=self.colors['primary'], fg=self.colors['white'], 
                                    font=("Segoe UI", 12, "bold"), padx=25, pady=10,
                                    relief='flat', cursor='hand2',
                                    activebackground='#2980b9')
        generate_enc_btn.pack(side='left', padx=(0, 15))
        
        delete_emp_btn = tk.Button(bottom_btn_frame, text="🗑️ Delete Employee", 
                                  command=self.gui.delete_selected_employee,
                                  bg=self.colors['danger'], fg=self.colors['white'], 
                                  font=("Segoe UI", 12, "bold"), padx=25, pady=10,
                                  relief='flat', cursor='hand2',
                                  activebackground='#c0392b')
        delete_emp_btn.pack(side='left')
        
        self.gui.emp_count_label = tk.Label(button_container, text="👤 Total Employees: 0", 
                                           font=("Segoe UI", 11, "bold"), 
                                           bg=self.colors['white'], fg=self.colors['success'])
        self.gui.emp_count_label.pack(pady=(10, 0))
        
        self.gui.refresh_employee_list()

class SettingsTab(BaseTab):
    """Settings Tab"""
    def create(self):
        settings_frame = ttk.Frame(self.gui.notebook, style='Card.TFrame')
        self.gui.notebook.add(settings_frame, text="⚙️ Settings")
        
        main_container = tk.Frame(settings_frame, bg=self.colors['white'])
        main_container.pack(fill='both', expand=True, padx=15, pady=15)
        
        # Database settings
        db_frame = tk.Frame(main_container, bg=self.colors['white'], relief='solid', bd=1)
        db_frame.pack(fill='x', pady=(0, 20))
        
        db_header = tk.Frame(db_frame, bg=self.colors['danger'], height=40)
        db_header.pack(fill='x')
        db_header.pack_propagate(False)
        
        tk.Label(db_header, text="🗄️ Database Settings", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['danger'], fg=self.colors['white']).pack(pady=8)
        
        db_controls = tk.Frame(db_frame, bg=self.colors['white'])
        db_controls.pack(fill='x', padx=20, pady=20)
        
        # Database management buttons
        db_btn_frame = tk.Frame(db_controls, bg=self.colors['white'])
        db_btn_frame.pack(fill='x', pady=10)
        
        # Configure button layout
        db_btn_frame.grid_columnconfigure(0, weight=1)
        db_btn_frame.grid_columnconfigure(1, weight=1)
        
        backup_db_btn = tk.Button(db_btn_frame, text="💾 Backup Database", 
                                 command=self.gui.backup_database,
                                 bg=self.colors['primary'], fg=self.colors['white'], 
                                 font=("Segoe UI", 12, "bold"), pady=12,
                                 relief='flat', cursor='hand2',
                                 activebackground='#2980b9')
        backup_db_btn.grid(row=0, column=0, sticky='ew', padx=(0, 5))
        
        verify_db_btn = tk.Button(db_btn_frame, text="🔍 Verify Database", 
                                 command=self.gui.verify_database,
                                 bg=self.colors['secondary'], fg=self.colors['white'], 
                                 font=("Segoe UI", 12, "bold"), pady=12,
                                 relief='flat', cursor='hand2',
                                 activebackground=self.colors['success'])
        verify_db_btn.grid(row=0, column=1, sticky='ew', padx=(5, 0))
        
        # Second row of database buttons
        export_data_btn = tk.Button(db_btn_frame, text="📤 Export All Data", 
                                   command=self.gui.export_all_data,
                                   bg=self.colors['info'], fg=self.colors['white'], 
                                   font=("Segoe UI", 12, "bold"), pady=12,
                                   relief='flat', cursor='hand2',
                                   activebackground='#138496')
        export_data_btn.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        
        # Database info
        db_info_frame = tk.Frame(db_controls, bg=self.colors['light'], relief='solid', bd=1)
        db_info_frame.pack(fill='x', pady=(10, 0))
        
        db_info_header = tk.Frame(db_info_frame, bg=self.colors['gray'], height=30)
        db_info_header.pack(fill='x')
        db_info_header.pack_propagate(False)
        
        tk.Label(db_info_header, text="📊 Database Status", 
                font=("Segoe UI", 11, "bold"), 
                bg=self.colors['gray'], fg=self.colors['white']).pack(pady=5)
        
        db_info_content = tk.Frame(db_info_frame, bg=self.colors['light'])
        db_info_content.pack(fill='x', padx=15, pady=10)
        
        # Get database file info
        try:
            db_path = "database/attendance.db"
            if os.path.exists(db_path):
                file_size = os.path.getsize(db_path)
                file_size_mb = file_size / (1024 * 1024)
                modified_time = datetime.fromtimestamp(os.path.getmtime(db_path))
                db_status = "✅ Active"
                size_text = f"{file_size_mb:.2f} MB" if file_size_mb > 1 else f"{file_size} bytes"
            else:
                db_status = "⚠️ Not Found"
                size_text = "0 bytes"
                modified_time = "Never"
        except:
            db_status = "❌ Error"
            size_text = "Unknown"
            modified_time = "Unknown"
        
        db_status_items = [
            ("📁", "Database File", db_path),
            ("📊", "Status", db_status),
            ("💾", "File Size", size_text),
            ("🕐", "Last Modified", modified_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(modified_time, datetime) else str(modified_time))
        ]
        
        for icon, label, value in db_status_items:
            item_frame = tk.Frame(db_info_content, bg=self.colors['light'])
            item_frame.pack(fill='x', pady=1)
            
            tk.Label(item_frame, text=f"{icon} {label}:", 
                    font=("Segoe UI", 10, "bold"), 
                    bg=self.colors['light'], fg=self.colors['dark']).pack(side='left')
            
            tk.Label(item_frame, text=str(value), 
                    font=("Segoe UI", 10), 
                    bg=self.colors['light'], fg=self.colors['info']).pack(side='right')
        
        # System info
        info_frame = tk.Frame(main_container, bg=self.colors['white'], relief='solid', bd=1)
        info_frame.pack(fill='both', expand=True)
        
        info_header = tk.Frame(info_frame, bg=self.colors['primary'], height=40)
        info_header.pack(fill='x')
        info_header.pack_propagate(False)
        
        tk.Label(info_header, text="📊 System Information", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['primary'], fg=self.colors['white']).pack(pady=8)
        
        info_content = tk.Frame(info_frame, bg=self.colors['white'])
        info_content.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Count unique employees from dataset folder
        unique_employees = 0
        if os.path.exists("dataset"):
            unique_employees = len([emp_folder for emp_folder in os.listdir("dataset") 
                                  if os.path.isdir(os.path.join("dataset", emp_folder))])
        
        # Info cards
        info_cards = [
            ("👥", "Registered Employees", unique_employees, self.colors['success']),
            ("🧠", "Face Encodings", len(self.gui.data['encodings']) if self.gui.data else 0, self.colors['info']),
            ("📁", "Dataset Path", "./dataset/", self.colors['warning']),
            ("💾", "Encodings Path", "./encodings/", self.colors['primary'])
        ]
        
        for i, (icon, label, value, color) in enumerate(info_cards):
            card = tk.Frame(info_content, bg=color, relief='flat', bd=0)
            card.pack(fill='x', pady=5)
            
            card_content = tk.Frame(card, bg=color)
            card_content.pack(fill='x', padx=15, pady=10)
            
            tk.Label(card_content, text=f"{icon} {label}:", 
                    font=("Segoe UI", 12, "bold"), 
                    bg=color, fg=self.colors['white']).pack(side='left')
            
            tk.Label(card_content, text=str(value), 
                    font=("Segoe UI", 12), 
                    bg=color, fg=self.colors['white']).pack(side='right')
        

        
