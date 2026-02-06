import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import face_recognition
import pickle
from datetime import datetime, date
from database import get_db
import threading
import os
import shutil
from PIL import Image, ImageTk
from registration_window import RegistrationWindow
from liveness_detection import LivenessDetector

class AttendanceSystemGUI:
    """Main GUI Application - Clean and Organized"""
    
    def __init__(self, root):
        self.root = root
        self.setup_window()
        self.setup_variables()
        self.load_encodings()
        self.create_interface()
        
    def setup_window(self):
        """Setup main window"""
        self.root.title("🎯 Face Recognition Attendance System")
        self.root.geometry("1400x900")
        self.root.configure(bg='#2c3e50')
        self.root.state('zoomed')
        
        # Color scheme
        self.colors = {
            'primary': '#3498db', 'secondary': '#2ecc71', 'danger': '#e74c3c',
            'warning': '#f39c12', 'dark': '#2c3e50', 'light': '#ecf0f1',
            'white': '#ffffff', 'gray': '#95a5a6', 'success': '#27ae60', 'info': '#17a2b8'
        }
        
    def setup_variables(self):
        """Initialize variables"""
        # Camera variables
        self.camera_running = False
        self.cap = None
        self.marked_today = set()
        
        # Liveness detection
        self.liveness_detector = LivenessDetector()
        self.liveness_enabled = True
        self.pending_recognition = {}  # Store recognized faces pending liveness verification
        

        
        # Data
        self.data = None
        
        # Registration window
        self.registration_window = None
        
    def load_encodings(self):
        """Load face encodings"""
        try:
            self.data = pickle.load(open("encodings/face_encodings.pkl", "rb"))
            print("Face encodings loaded successfully")
        except FileNotFoundError:
            messagebox.showwarning("Warning", "Face encodings not found. Please generate encodings first.")
            self.data = {"encodings": [], "names": []}
    
    def create_interface(self):
        """Create main interface"""
        # Configure styles
        self.configure_styles()
        
        # Header
        self.create_header()
        
        # Main container with tabs
        main_container = tk.Frame(self.root, bg=self.colors['light'])
        main_container.pack(fill='both', expand=True, padx=20, pady=20)
        
        self.notebook = ttk.Notebook(main_container, style='TNotebook')
        self.notebook.pack(fill='both', expand=True)
        
        # Create all tabs
        self.create_camera_tab()
        self.create_attendance_tab()
        self.create_employee_tab()
        self.create_settings_tab()
        
        # Start periodic refresh
        self.schedule_attendance_refresh()
    
    def configure_styles(self):
        """Configure TTK styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('TNotebook', background=self.colors['dark'])
        style.configure('TNotebook.Tab', background=self.colors['gray'],
                       foreground=self.colors['white'], padding=[20, 10],
                       font=('Segoe UI', 11, 'bold'))
        style.map('TNotebook.Tab', background=[('selected', self.colors['primary'])],
                 foreground=[('selected', self.colors['white'])])
        
        style.configure('Card.TFrame', background=self.colors['white'],
                       relief='raised', borderwidth=2)
        
        style.configure("Treeview", background=self.colors['light'],
                       foreground=self.colors['dark'], fieldbackground=self.colors['light'],
                       font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=self.colors['primary'],
                       foreground=self.colors['white'], font=("Segoe UI", 11, "bold"))
    
    def create_header(self):
        """Create header section"""
        header_frame = tk.Frame(self.root, bg=self.colors['dark'], height=100)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        
        title_frame = tk.Frame(header_frame, bg=self.colors['dark'])
        title_frame.pack(expand=True)
        
        tk.Label(title_frame, text="🎯 Face Recognition Attendance System", 
                font=("Segoe UI", 24, "bold"), bg=self.colors['dark'], 
                fg=self.colors['white']).pack(pady=20)
    
    # ==================== TAB CREATION METHODS ====================
    
    def create_camera_tab(self):
        """Create live attendance tab"""
        from gui_components import CameraTab
        CameraTab(self).create()
    
    def create_attendance_tab(self):
        """Create attendance records tab"""
        from gui_components import AttendanceTab
        AttendanceTab(self).create()
    
    def create_employee_tab(self):
        """Create employee management tab"""
        from gui_components import EmployeeTab
        EmployeeTab(self).create()
    
    def create_settings_tab(self):
        """Create settings tab"""
        from gui_components import SettingsTab
        SettingsTab(self).create()
    
    # ==================== CAMERA METHODS ====================
    
    def start_camera(self):
        """Start camera for live attendance"""
        if not self.camera_running:
            self.camera_running = True
            self.cap = cv2.VideoCapture(0)
            self.start_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            self.status_label.config(text="📷 Camera: Running", fg=self.colors['success'])
            
            self.marked_today.clear()
            self.refresh_today_attendance()
            
            self.camera_thread = threading.Thread(target=self.camera_loop)
            self.camera_thread.daemon = True
            self.camera_thread.start()
    
    def stop_camera(self):
        """Stop camera"""
        self.camera_running = False
        if self.cap:
            self.cap.release()
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.status_label.config(text="📷 Camera: Stopped", fg=self.colors['danger'])
        self.recognition_label.config(text="👤 No face detected", fg=self.colors['gray'])
        self.camera_label.config(image='', text="📹 Camera feed will appear here\n\nClick 'Start Camera' to begin")
        self.refresh_today_attendance()
    
    def toggle_liveness(self):
        """Toggle liveness detection on/off"""
        self.liveness_enabled = self.liveness_var.get()
        if not self.liveness_enabled:
            self.liveness_detector.reset()
    
    def camera_loop(self):
        """Main camera loop with liveness detection and face quality analysis"""
        while self.camera_running:
            ret, frame = self.cap.read()
            if not ret:
                break
                
            # Process frame
            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
            
            # Analyze frame quality and lighting
            quality_feedback = self.analyze_frame_quality(frame, face_locations)
            
            # Liveness detection
            liveness_status = "Liveness detection disabled"
            is_blinking = False
            if self.liveness_enabled and len(face_locations) > 0:
                is_blinking, ear_value, liveness_status = self.liveness_detector.detect_blink(frame)
            
            recognized_names = []
            
            # If no faces detected, provide guidance
            if len(face_locations) == 0:
                self.liveness_detector.reset()  # Reset liveness when no face
                self.root.after(0, lambda: self.update_recognition_status(quality_feedback, "gray"))
            else:
                # Process face recognition
                for face_encoding in face_encodings:
                    matches = face_recognition.compare_faces(self.data["encodings"], face_encoding)
                    name = "Unknown"
                    
                    if True in matches:
                        first_match_index = matches.index(True)
                        name = self.data["names"][first_match_index]
                        recognized_names.append(name)
                        
                        if name not in self.marked_today:
                            # Check liveness before marking attendance
                            if not self.liveness_enabled or self.liveness_detector.is_person_live():
                                success = self.mark_attendance(name)
                                if success:
                                    self.marked_today.add(name)
                                    self.liveness_detector.reset()  # Reset for next person
                                    self.root.after(0, self.refresh_today_attendance)
                                    self.root.after(100, self.refresh_attendance_table)
                                    self.root.after(0, lambda n=name: self.update_recognition_status(f"✓ {n} - Attendance Marked Successfully", "green"))
                                else:
                                    # Check if already marked today
                                    self.marked_today.add(name)  # Add to prevent repeated attempts
                                    self.root.after(0, lambda n=name: self.update_recognition_status(f"{n} - Already Marked Today", "orange"))
                            else:
                                # Show liveness status for recognized person
                                self.root.after(0, lambda n=name, s=liveness_status: self.update_recognition_status(f"{n} - {s}", "orange"))
                        else:
                            self.root.after(0, lambda n=name: self.update_recognition_status(f"{n} - Already Marked Today", "orange"))
                    else:
                        recognized_names.append("Unknown")
                        # Reset liveness for unknown faces
                        self.liveness_detector.reset()
                        # Provide specific guidance for unknown faces
                        if quality_feedback != "Face detected - Good quality":
                            self.root.after(0, lambda: self.update_recognition_status(quality_feedback, "red"))
                        else:
                            self.root.after(0, lambda: self.update_recognition_status("❌ Unknown Person - Please register first", "red"))
            
            # Draw rectangles, names, and quality indicators
            for i, (top, right, bottom, left) in enumerate(face_locations):
                top *= 4; right *= 4; bottom *= 4; left *= 4
                
                # Analyze face quality for this specific face
                face_roi = frame[top:bottom, left:right]
                face_quality = self.analyze_face_quality(face_roi)
                
                if i < len(recognized_names):
                    # Color based on recognition and quality
                    if recognized_names[i] == "Unknown":
                        color = (0, 0, 255)  # Red for unknown
                    else:
                        color = (0, 255, 0)  # Green for recognized
                    
                    # Draw rectangle around face
                    cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                    
                    # Draw name label
                    cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
                    cv2.putText(frame, recognized_names[i], (left + 6, bottom - 6), 
                               cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)
                    
                    # Draw quality indicator
                    if face_quality != "Good":
                        cv2.rectangle(frame, (left, top - 25), (right, top), (0, 165, 255), cv2.FILLED)
                        cv2.putText(frame, face_quality, (left + 6, top - 6), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
                    # Draw liveness status for recognized faces
                    if self.liveness_enabled and recognized_names[i] != "Unknown":
                        liveness_color = (0, 255, 0) if self.liveness_detector.is_person_live() else (255, 165, 0)
                        y_offset = top - 50 if face_quality != "Good" else top - 25
                        cv2.rectangle(frame, (left, y_offset), (right, y_offset + 25), liveness_color, cv2.FILLED)
                        
                        # Truncate long liveness messages
                        display_status = liveness_status[:20] + "..." if len(liveness_status) > 20 else liveness_status
                        cv2.putText(frame, display_status, (left + 6, y_offset + 18), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
            
            # Display frame
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_resized = cv2.resize(frame_rgb, (640, 480))
            img = Image.fromarray(frame_resized)
            imgtk = ImageTk.PhotoImage(image=img)
            self.root.after(0, self.update_camera_display, imgtk)
    
    def analyze_frame_quality(self, frame, face_locations):
        """Analyze overall frame quality and provide guidance"""
        # Convert to grayscale for analysis
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Calculate brightness
        brightness = cv2.mean(gray)[0]
        
        # Calculate contrast (standard deviation)
        contrast = cv2.meanStdDev(gray)[1][0][0]
        
        # Check for faces
        if len(face_locations) == 0:
            if brightness < 50:
                return "💡 Too dark - Please improve lighting"
            elif brightness > 200:
                return "☀️ Too bright - Reduce lighting or move away from light"
            elif contrast < 30:
                return "📷 Low contrast - Adjust lighting or camera angle"
            else:
                return "👤 No face detected - Please position face in frame"
        else:
            # Face detected, check quality
            if brightness < 60:
                return "💡 Face detected but lighting too low - Please improve lighting"
            elif brightness > 190:
                return "☀️ Face detected but too bright - Please reduce lighting"
            elif contrast < 25:
                return "📷 Face detected but low contrast - Please adjust lighting"
            else:
                return "Face detected - Good quality"
    
    def analyze_face_quality(self, face_roi):
        """Analyze specific face region quality"""
        if face_roi.size == 0:
            return "No Face"
        
        # Convert to grayscale
        gray_face = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
        
        # Calculate face-specific metrics
        face_brightness = cv2.mean(gray_face)[0]
        face_contrast = cv2.meanStdDev(gray_face)[1][0][0]
        
        # Calculate sharpness using Laplacian variance
        laplacian_var = cv2.Laplacian(gray_face, cv2.CV_64F).var()
        
        # Determine quality
        if face_brightness < 50:
            return "Too Dark"
        elif face_brightness > 200:
            return "Too Bright"
        elif face_contrast < 20:
            return "Low Contrast"
        elif laplacian_var < 100:
            return "Blurry"
        else:
            return "Good"
    
    def update_camera_display(self, imgtk):
        """Update camera display"""
        self.camera_label.config(image=imgtk, text="")
        self.camera_label.image = imgtk
    
    def update_recognition_status(self, text, color):
        """Update recognition status"""
        color_map = {'green': self.colors['success'], 'orange': self.colors['warning'], 
                    'red': self.colors['danger'], 'gray': self.colors['gray']}
        actual_color = color_map.get(color, color)
        self.recognition_label.config(text=f"👤 {text}", fg=actual_color)
    
    # ==================== ATTENDANCE METHODS ====================
    
    def mark_attendance(self, emp_id):
        """Mark attendance in database"""
        try:
            print(f"🔍 Attempting to mark attendance for: {emp_id}")
            db = get_db()
            cursor = db.cursor()
            
            today = datetime.now().date()
            now = datetime.now().time()
            
            # Convert to strings for SQLite compatibility
            today_str = today.strftime('%Y-%m-%d')
            now_str = now.strftime('%H:%M:%S')
            
            print(f"🔍 Date: {today_str}, Time: {now_str}")
            
            # Check if already marked today
            cursor.execute("SELECT * FROM attendance WHERE emp_id=? AND date=?", (emp_id, today_str))
            result = cursor.fetchone()
            
            print(f"🔍 Existing record: {result}")
            
            if result is None:
                print(f"🔍 Inserting new attendance record...")
                cursor.execute("INSERT INTO attendance (emp_id, date, time, status) VALUES (?,?,?,?)",
                              (emp_id, today_str, now_str, "Present"))
                db.commit()
                
                # Verify insertion
                cursor.execute("SELECT * FROM attendance WHERE emp_id=? AND date=?", (emp_id, today_str))
                verify = cursor.fetchone()
                print(f"🔍 Verification: {verify}")
                
                cursor.close()
                db.close()
                
                if verify:
                    print(f"✅ Successfully marked attendance for {emp_id}")
                    return True
                else:
                    print(f"❌ Failed to verify attendance record")
                    return False
            else:
                print(f"⚠️ Attendance already marked for {emp_id} today")
                cursor.close()
                db.close()
                return False
                
        except Exception as e:
            print(f"❌ CRITICAL ERROR marking attendance: {e}")
            print(f"❌ Error type: {type(e).__name__}")
            import traceback
            print(f"❌ Full traceback: {traceback.format_exc()}")
            try:
                if 'cursor' in locals():
                    cursor.close()
                if 'db' in locals():
                    db.close()
            except:
                pass
            return False
    
    def refresh_today_attendance(self):
        """Refresh today's attendance list"""
        try:
            db = get_db()
            cursor = db.cursor()
            today = datetime.now().date().strftime('%Y-%m-%d')  # Convert to string
            cursor.execute("SELECT emp_id, time FROM attendance WHERE date=? ORDER BY time", (today,))
            records = cursor.fetchall()
            
            self.today_listbox.delete(0, tk.END)
            for record in records:
                self.today_listbox.insert(tk.END, f"{record[0]} - {record[1]}")
            
            cursor.close()
            db.close()
        except Exception as e:
            print(f"Error refreshing today's attendance: {e}")
    

    
    def show_all_attendance(self):
        """Show all attendance records"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute("SELECT * FROM attendance ORDER BY date DESC, time DESC")
            records = cursor.fetchall()
            
            for item in self.attendance_tree.get_children():
                self.attendance_tree.delete(item)
            
            for record in records:
                # Skip ID column (index 0), show only emp_id, date, time, status
                display_record = record[1:]  # Skip first column (ID)
                self.attendance_tree.insert('', 'end', values=display_record)
            
            if hasattr(self, 'records_count_label'):
                self.records_count_label.config(text=f"📈 Total Records: {len(records)}")
            
            cursor.close()
            db.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load attendance records: {e}")
    
    def refresh_attendance_table(self):
        """Refresh the main attendance records table"""
        try:
            # Check if attendance_tree exists (user might be on different tab)
            if hasattr(self, 'attendance_tree'):
                db = get_db()
                cursor = db.cursor()
                cursor.execute("SELECT * FROM attendance ORDER BY date DESC, time DESC")
                records = cursor.fetchall()
                
                # Clear existing records
                for item in self.attendance_tree.get_children():
                    self.attendance_tree.delete(item)
                
                # Add updated records
                for record in records:
                    # Skip ID column (index 0), show only emp_id, date, time, status
                    display_record = record[1:]  # Skip first column (ID)
                    self.attendance_tree.insert('', 'end', values=display_record)
                
                # Update record count
                if hasattr(self, 'records_count_label'):
                    self.records_count_label.config(text=f"📈 Total Records: {len(records)}")
                
                cursor.close()
                db.close()
                print(f"Refreshed attendance table with {len(records)} records")
                
        except Exception as e:
            print(f"Error refreshing attendance table: {e}")
    
    def force_refresh_attendance(self):
        """Force refresh attendance records - called by refresh button"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute("SELECT * FROM attendance ORDER BY date DESC, time DESC")
            records = cursor.fetchall()
            
            # Clear existing records
            for item in self.attendance_tree.get_children():
                self.attendance_tree.delete(item)
            
            # Add updated records
            for record in records:
                # Skip ID column (index 0), show only emp_id, date, time, status
                display_record = record[1:]  # Skip first column (ID)
                self.attendance_tree.insert('', 'end', values=display_record)
            
            # Update record count
            if hasattr(self, 'records_count_label'):
                self.records_count_label.config(text=f"📈 Total Records: {len(records)}")
            
            cursor.close()
            db.close()
            
            # Show success message
            messagebox.showinfo("Refresh Complete", f"✅ Refreshed attendance records!\n\nTotal records: {len(records)}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh attendance records: {e}")
    
    def clear_attendance_display(self):
        """Clear the attendance display"""
        try:
            # Clear the tree view
            for item in self.attendance_tree.get_children():
                self.attendance_tree.delete(item)
            
            # Update record count
            if hasattr(self, 'records_count_label'):
                self.records_count_label.config(text="📈 Total Records: 0")
            
            messagebox.showinfo("Display Cleared", "Attendance display cleared.\nClick 'Refresh Records' to reload data.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to clear display: {e}")
    
    def clear_all_attendance_records(self):
        """Clear all attendance records from database"""
        try:
            # Confirmation dialog
            result = messagebox.askyesno(
                "⚠️ Confirm Delete", 
                "Are you sure you want to delete ALL attendance records?\n\n"
                "This action cannot be undone!\n\n"
                "All attendance history will be permanently lost.",
                icon='warning'
            )
            
            if result:
                # Second confirmation for safety
                final_confirm = messagebox.askyesno(
                    "🚨 Final Confirmation", 
                    "LAST WARNING!\n\n"
                    "This will permanently delete ALL attendance records.\n"
                    "Are you absolutely sure?",
                    icon='warning'
                )
                
                if final_confirm:
                    # Delete all records from database
                    db = get_db()
                    cursor = db.cursor()
                    cursor.execute("DELETE FROM attendance")
                    db.commit()
                    cursor.close()
                    
                    # Clear the display
                    for item in self.attendance_tree.get_children():
                        self.attendance_tree.delete(item)
                    
                    # Update record count
                    if hasattr(self, 'records_count_label'):
                        self.records_count_label.config(text="📈 Total Records: 0")
                    
                    # Clear today's attendance tracking
                    self.marked_today.clear()
                    self.refresh_today_attendance()
                    
                    messagebox.showinfo("✅ Records Cleared", 
                                      "All attendance records have been permanently deleted.")
                    
                else:
                    messagebox.showinfo("Cancelled", "Operation cancelled. Records preserved.")
            else:
                messagebox.showinfo("Cancelled", "Operation cancelled. Records preserved.")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to clear records: {e}")
    
    # ==================== EMPLOYEE METHODS ====================
    
    def refresh_employee_list(self):
        """Refresh employee list"""
        self.employee_listbox.delete(0, tk.END)
        count = 0
        if os.path.exists("dataset"):
            for emp_folder in os.listdir("dataset"):
                emp_path = os.path.join("dataset", emp_folder)
                if os.path.isdir(emp_path):
                    image_count = len([f for f in os.listdir(emp_path) 
                                     if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
                    self.employee_listbox.insert(tk.END, f"👤 {emp_folder} ({image_count} images)")
                    count += 1
        
        if hasattr(self, 'emp_count_label'):
            self.emp_count_label.config(text=f"👤 Total Employees: {count}")
    
    def generate_encodings(self):
        """Generate face encodings from dataset"""
        from core_functions import EncodingGenerator
        EncodingGenerator(self).generate()
    
    def delete_selected_employee(self):
        """Delete selected employee"""
        try:
            # Get selected item
            selection = self.employee_listbox.curselection()
            if not selection:
                messagebox.showwarning("Warning", "Please select an employee to delete!")
                return
            
            # Get employee name from selection
            selected_text = self.employee_listbox.get(selection[0])
            # Extract employee name (format: "👤 emp_name (X images)")
            emp_name = selected_text.split("👤 ")[1].split(" (")[0]
            
            # Confirm deletion
            response = messagebox.askyesno("Confirm Deletion", 
                                          f"Are you sure you want to delete employee '{emp_name}'?\n\n"
                                          f"This will:\n"
                                          f"• Delete all photos from dataset folder\n"
                                          f"• Remove face encodings\n"
                                          f"• Keep attendance records (for history)\n\n"
                                          f"This action cannot be undone!")
            
            if not response:
                return
            
            # Delete employee folder
            import shutil
            emp_folder = f"dataset/{emp_name}"
            if os.path.exists(emp_folder):
                shutil.rmtree(emp_folder)
                print(f"Deleted folder: {emp_folder}")
            
            # Remove from encodings
            if os.path.exists("encodings/face_encodings.pkl"):
                data = pickle.load(open("encodings/face_encodings.pkl", "rb"))
                
                # Filter out this employee's encodings
                new_encodings = []
                new_names = []
                for i, name in enumerate(data["names"]):
                    if name != emp_name:
                        new_encodings.append(data["encodings"][i])
                        new_names.append(name)
                
                # Save updated encodings
                updated_data = {"encodings": new_encodings, "names": new_names}
                with open("encodings/face_encodings.pkl", "wb") as f:
                    pickle.dump(updated_data, f)
                
                # Update loaded data
                self.data = updated_data
                print(f"Removed {emp_name} from encodings")
            
            # Refresh employee list
            self.refresh_employee_list()
            
            # Show success message
            messagebox.showinfo("Success", f"Employee '{emp_name}' has been deleted successfully!\n\n"
                                          f"Note: Attendance records have been preserved for historical purposes.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete employee: {e}")
    

    
    # ==================== SETTINGS METHODS ====================
    
    def backup_database(self):
        """Create a backup of the database in project backup folder"""
        try:
            import shutil
            import os
            
            # Create backup folder if it doesn't exist
            backup_dir = "backup"
            if not os.path.exists(backup_dir):
                os.makedirs(backup_dir)
            
            # Create backup filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"attendance_backup_{timestamp}.db"
            backup_path = os.path.join(backup_dir, backup_filename)
            
            # Copy database file
            shutil.copy2("database/attendance.db", backup_path)
            
            # Get full path for display
            full_path = os.path.abspath(backup_path)
            
            messagebox.showinfo("Backup Complete", 
                              f"✅ Database backup successful!\n\n"
                              f"📁 Backup saved to:\n{backup_path}\n\n"
                              f"📂 Full path:\n{full_path}")
            
        except Exception as e:
            messagebox.showerror("Backup Error", f"Failed to backup database:\n{str(e)}")
    
    def verify_database(self):
        """Verify database integrity and show statistics"""
        try:
            db = get_db()
            cursor = db.cursor()
            
            # Check if table exists and get record count
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='attendance'")
            table_exists = cursor.fetchone() is not None
            
            if table_exists:
                cursor.execute("SELECT COUNT(*) FROM attendance")
                total_records = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT emp_id) FROM attendance")
                unique_employees = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(DISTINCT date) FROM attendance")
                unique_dates = cursor.fetchone()[0]
                
                # Get date range
                cursor.execute("SELECT MIN(date), MAX(date) FROM attendance")
                date_range = cursor.fetchone()
                
                verification_msg = f"✅ Database Verification Complete!\n\n"
                verification_msg += f"📊 Total Records: {total_records}\n"
                verification_msg += f"👥 Unique Employees: {unique_employees}\n"
                verification_msg += f"📅 Days with Records: {unique_dates}\n"
                
                if date_range[0] and date_range[1]:
                    verification_msg += f"📆 Date Range: {date_range[0]} to {date_range[1]}\n"
                
                verification_msg += f"\n🗄️ Database Status: Healthy"
                
                messagebox.showinfo("Database Verification", verification_msg)
            else:
                messagebox.showwarning("Warning", "Attendance table not found. Database will be created when first record is added.")
            
            cursor.close()
            db.close()
            
        except Exception as e:
            messagebox.showerror("Error", f"Database verification failed: {e}")
    
    def export_all_data(self):
        """Export attendance data to project backup folder"""
        try:
            import csv
            import os
            
            # Create backup folder if it doesn't exist
            backup_dir = "backup"
            if not os.path.exists(backup_dir):
                os.makedirs(backup_dir)
            
            # Create filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"attendance_export_{timestamp}.csv"
            export_path = os.path.join(backup_dir, filename)
            
            # Get all attendance records
            db = get_db()
            cursor = db.cursor()
            cursor.execute("SELECT * FROM attendance ORDER BY date DESC, time DESC")
            records = cursor.fetchall()
            cursor.close()
            db.close()
            
            # Export to CSV
            with open(export_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # Write header
                writer.writerow(['ID', 'Employee_ID', 'Date', 'Time', 'Status', 'Created_At'])
                
                # Write data
                for record in records:
                    writer.writerow(record)
            
            # Get full path for display
            full_path = os.path.abspath(export_path)
            
            # Show success message
            messagebox.showinfo("Export Complete", 
                              f"✅ Export successful!\n\n"
                              f"📊 Exported {len(records)} attendance records\n"
                              f"📁 File saved to:\n{export_path}\n\n"
                              f"📂 Full path:\n{full_path}\n\n"
                              f"You can now open this file in Excel!")
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Export failed:\n{str(e)}")
    

    
    def schedule_attendance_refresh(self):
        """Schedule periodic refresh"""
        self.refresh_today_attendance()
        self.root.after(30000, self.schedule_attendance_refresh)
    

    
    def open_registration_window(self):
        """Open the separate registration window"""
        if self.registration_window is None:
            self.registration_window = RegistrationWindow(self)
        self.registration_window.open_window()

def main():
    """Main application entry point"""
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