import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import face_recognition
import pickle
import threading
import os
from datetime import datetime
from PIL import Image, ImageTk
from liveness_detection import LivenessDetector
from database import write_audit_log

class RegistrationWindow:
    
    def __init__(self, parent_gui):
        self.parent_gui = parent_gui
        self.window = None
        self.setup_variables()
        
    def setup_variables(self):
        self.registration_camera_running = False
        self.registration_cap = None
        self.captured_images = []
        self.registration_name = ""
        
        # Liveness detection for registration
        self.liveness_detector = LivenessDetector()
        self.liveness_enabled = True
        
        # Colors (same as main app)
        self.colors = {
            'primary': '#3498db', 'secondary': '#2ecc71', 'danger': '#e74c3c',
            'warning': '#f39c12', 'dark': '#2c3e50', 'light': '#ecf0f1',
            'white': '#ffffff', 'gray': '#95a5a6', 'success': '#27ae60', 'info': '#17a2b8'
        }
    
    def open_window(self):
        """Open the registration window"""
        if self.window is not None:
            self.window.lift()
            return
            
        self.window = tk.Toplevel(self.parent_gui.root)
        self.window.title("🎯 Employee Registration ")
        self.window.configure(bg=self.colors['dark'])
        self.window.resizable(True, True)
        
        # Set minimum size but allow dynamic resizing
        self.window.minsize(1200, 800)
        
        # Start maximized for best experience
        self.window.state('zoomed')
        
        # Make window modal
        self.window.transient(self.parent_gui.root)
        self.window.grab_set()
        
        # Handle window closing
        self.window.protocol("WM_DELETE_WINDOW", self.close_window)
        
        self.create_interface()
        
        # Center the window
        self.center_window()
    
    def center_window(self):
        """Center the window on screen if not maximized"""
        if self.window.state() != 'zoomed':
            self.window.update_idletasks()
            width = self.window.winfo_width()
            height = self.window.winfo_height()
            x = (self.window.winfo_screenwidth() // 2) - (width // 2)
            y = (self.window.winfo_screenheight() // 2) - (height // 2)
            self.window.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_interface(self):
        """Create the registration interface"""
        # Header
        self.create_header()
        
        # Main content
        main_container = tk.Frame(self.window, bg=self.colors['light'])
        main_container.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Create main layout
        self.create_main_layout(main_container)
    
    def create_header(self):
        """Create header section"""
        header_frame = tk.Frame(self.window, bg=self.colors['dark'], height=80)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        
        title_frame = tk.Frame(header_frame, bg=self.colors['dark'])
        title_frame.pack(expand=True)
        
        tk.Label(title_frame, text="📸 Employee Registration System", 
                font=("Segoe UI", 20, "bold"), 
                bg=self.colors['dark'], fg=self.colors['white']).pack(pady=15)
        
        # tk.Label(title_frame, text="Register new employees with high-quality face capture", 
        #         font=("Segoe UI", 11), 
        #         bg=self.colors['dark'], fg=self.colors['gray']).pack()
    
    def create_main_layout(self, parent):
        """Create main layout with left and right panels"""
        # Main layout - left and right panels with dynamic sizing
        main_layout = tk.Frame(parent, bg=self.colors['white'])
        main_layout.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Configure grid weights for responsive layout
        main_layout.grid_rowconfigure(0, weight=1)
        main_layout.grid_columnconfigure(0, weight=2)  # Left panel gets 2/3 of space
        main_layout.grid_columnconfigure(1, weight=1)  # Right panel gets 1/3 of space
        
        # Left panel - Camera and controls (responsive)
        left_panel = tk.Frame(main_layout, bg=self.colors['white'])
        left_panel.grid(row=0, column=0, sticky='nsew', padx=(0, 10))
        
        self.create_camera_section(left_panel)
        
        # Right panel - Instructions and preview (responsive)
        right_panel = tk.Frame(main_layout, bg=self.colors['white'])
        right_panel.grid(row=0, column=1, sticky='nsew', padx=(10, 0))
        
        self.create_right_panel(right_panel)
    
    def create_camera_section(self, parent):
        """Create camera section with dynamic layout"""
        # Configure parent for responsive layout
        parent.grid_rowconfigure(1, weight=1)  # Camera area expands
        parent.grid_columnconfigure(0, weight=1)
        
        # Employee input section
        input_frame = tk.Frame(parent, bg=self.colors['white'], relief='solid', bd=1)
        input_frame.grid(row=0, column=0, sticky='ew', pady=(0, 15))
        
        # Input header
        input_header = tk.Frame(input_frame, bg=self.colors['success'], height=50)
        input_header.pack(fill='x')
        input_header.pack_propagate(False)
        
        tk.Label(input_header, text="👤 Employee Information", 
                font=("Segoe UI", 16, "bold"), 
                bg=self.colors['success'], fg=self.colors['white']).pack(pady=12)
        
        # Input fields
        input_content = tk.Frame(input_frame, bg=self.colors['white'])
        input_content.pack(fill='x', padx=30, pady=20)
        
        tk.Label(input_content, text="Employee ID/Name:", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['white'], fg=self.colors['dark']).pack(anchor='w', pady=(0, 5))
        
        self.reg_name_var = tk.StringVar()
        self.reg_name_entry = tk.Entry(input_content, textvariable=self.reg_name_var, 
                                       font=("Segoe UI", 14), relief='solid', bd=2,
                                       bg=self.colors['light'], fg=self.colors['dark'])
        self.reg_name_entry.pack(fill='x', ipady=8, pady=(0, 15))
        
        # Control buttons - responsive layout
        btn_frame = tk.Frame(input_content, bg=self.colors['white'])
        btn_frame.pack(fill='x')
        
        # Configure button frame for responsive layout
        btn_frame.grid_columnconfigure(0, weight=1)
        btn_frame.grid_columnconfigure(1, weight=1)
        btn_frame.grid_columnconfigure(2, weight=1)
        
        self.reg_start_btn = tk.Button(btn_frame, text="📹 Start Camera", 
                                       command=self.start_registration_camera, 
                                       bg=self.colors['primary'], fg=self.colors['white'],
                                       font=("Segoe UI", 12, "bold"), 
                                       pady=12, relief='flat',
                                       cursor='hand2', activebackground='#2980b9')
        self.reg_start_btn.grid(row=0, column=0, sticky='ew', padx=(0, 5))
        
        self.reg_capture_btn = tk.Button(btn_frame, text="📷 Capture Photo", 
                                         command=self.capture_registration_photo, 
                                         bg=self.colors['warning'], fg=self.colors['white'],
                                         font=("Segoe UI", 12, "bold"), 
                                         pady=12, relief='flat',
                                         cursor='hand2', state='disabled',
                                         activebackground='#e67e22')
        self.reg_capture_btn.grid(row=0, column=1, sticky='ew', padx=5)
        
        self.reg_stop_btn = tk.Button(btn_frame, text="⏹️ Stop Camera", 
                                      command=self.stop_registration_camera, 
                                      bg=self.colors['danger'], fg=self.colors['white'],
                                      font=("Segoe UI", 12, "bold"), 
                                      pady=12, relief='flat',
                                      cursor='hand2', state='disabled',
                                      activebackground='#c0392b')
        self.reg_stop_btn.grid(row=0, column=2, sticky='ew', padx=(5, 0))
        
        # Status
        self.reg_status_label = tk.Label(input_content, text="📷 Camera: Stopped | Photos: 0/5", 
                                        font=("Segoe UI", 12, "bold"), 
                                        bg=self.colors['white'], fg=self.colors['gray'])
        self.reg_status_label.pack(pady=(15, 0))
        
        # Camera display - responsive
        camera_frame = tk.Frame(parent, bg=self.colors['white'], relief='solid', bd=1)
        camera_frame.grid(row=1, column=0, sticky='nsew')
        
        # Camera header
        camera_header = tk.Frame(camera_frame, bg=self.colors['info'], height=40)
        camera_header.pack(fill='x')
        camera_header.pack_propagate(False)
        
        tk.Label(camera_header, text="📹 Live Camera Feed", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['info'], fg=self.colors['white']).pack(pady=8)
        
        # Camera display area - responsive
        camera_container = tk.Frame(camera_frame, bg=self.colors['dark'])
        camera_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.reg_camera_label = tk.Label(camera_container, 
                                         text="📹 Registration Camera\n\n"
                                              "1. Enter employee name above\n"
                                              "2. Click 'Start Camera'\n"
                                              "3. Position face in frame\n"
                                              "4. Capture 5 high-quality photos", 
                                         bg=self.colors['dark'], fg=self.colors['light'], 
                                         font=("Segoe UI", 14), justify='center')
        self.reg_camera_label.pack(fill='both', expand=True)
    
    def create_right_panel(self, parent):
        """Create right panel with instructions and preview - responsive layout"""
        # Configure parent for responsive layout
        parent.grid_rowconfigure(1, weight=1)  # Preview area expands
        parent.grid_columnconfigure(0, weight=1)
        
        # Instructions
        instructions_frame = tk.Frame(parent, bg=self.colors['white'], relief='solid', bd=1)
        instructions_frame.grid(row=0, column=0, sticky='ew', pady=(0, 15))
        
        inst_header = tk.Frame(instructions_frame, bg=self.colors['warning'], height=40)
        inst_header.pack(fill='x')
        inst_header.pack_propagate(False)
        
        tk.Label(inst_header, text="📋 Registration Guide", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['warning'], fg=self.colors['white']).pack(pady=8)
        
        inst_content = tk.Frame(instructions_frame, bg=self.colors['light'])
        inst_content.pack(fill='x', padx=15, pady=15)
        
        instructions = [
            "1. Enter unique employee ID/name",
            "2. Click 'Start Camera' to begin",
            "3. Position face clearly in frame",
            "4. Follow lighting guidance on screen",
            "5. Capture 5 photos from different angles",
            "6. Click 'Register Employee' to complete",
            "",
            " Tips for best results:",
            "• Good lighting on face",
            "• Look directly at camera",
            "• Avod shadows",
            "• Capture from different angles",
        ]
        
        for inst in instructions:
            if inst == "":
                tk.Label(inst_content, text="", bg=self.colors['light']).pack(pady=2)
            else:
                tk.Label(inst_content, text=inst, 
                        font=("Segoe UI", 10), 
                        bg=self.colors['light'], fg=self.colors['dark'],
                        anchor='w').pack(fill='x', pady=1)
        
        # Photo preview - responsive
        preview_frame = tk.Frame(parent, bg=self.colors['white'], relief='solid', bd=1)
        preview_frame.grid(row=1, column=0, sticky='nsew', pady=(0, 10))
        
        preview_header = tk.Frame(preview_frame, bg=self.colors['primary'], height=40)
        preview_header.pack(fill='x')
        preview_header.pack_propagate(False)
        
        tk.Label(preview_header, text="📸 Captured Photos", 
                font=("Segoe UI", 14, "bold"), 
                bg=self.colors['primary'], fg=self.colors['white']).pack(pady=8)
        
        # Preview container with scrollbar - responsive
        preview_container = tk.Frame(preview_frame, bg=self.colors['light'])
        preview_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.preview_canvas = tk.Canvas(preview_container, bg=self.colors['light'], 
                                       highlightthickness=0)
        preview_scrollbar = ttk.Scrollbar(preview_container, orient='vertical', 
                                         command=self.preview_canvas.yview)
        self.preview_frame_inner = tk.Frame(self.preview_canvas, bg=self.colors['light'])
        
        self.preview_frame_inner.bind("<Configure>", 
                                     lambda e: self.preview_canvas.configure(
                                         scrollregion=self.preview_canvas.bbox("all")))
        
        self.preview_canvas.create_window((0, 0), window=self.preview_frame_inner, anchor="nw")
        self.preview_canvas.configure(yscrollcommand=preview_scrollbar.set)
        
        self.preview_canvas.pack(side='left', fill='both', expand=True)
        preview_scrollbar.pack(side='right', fill='y')
        
        # Register button - Always visible at bottom with responsive sizing
        register_btn_frame = tk.Frame(parent, bg=self.colors['white'])
        register_btn_frame.grid(row=2, column=0, sticky='ew', pady=(10, 0))
        
        # Configure register button frame
        register_btn_frame.grid_columnconfigure(0, weight=1)
        
        # Status message
        self.reg_status_msg = tk.Label(register_btn_frame, text="📷 Capture at least 3 photos to enable registration", 
                                      font=("Segoe UI", 12, "bold"), 
                                      bg=self.colors['white'], fg=self.colors['warning'])
        self.reg_status_msg.grid(row=0, column=0, pady=(10, 5), sticky='ew')
        
        self.reg_register_btn = tk.Button(register_btn_frame, text="✅ Register Employee", 
                                         command=self.register_new_employee, 
                                         bg=self.colors['success'], fg=self.colors['white'],
                                         font=("Segoe UI", 16, "bold"), 
                                         pady=15, relief='flat',
                                         cursor='hand2', state='disabled',
                                         activebackground='#27ae60')
        self.reg_register_btn.grid(row=1, column=0, pady=(5, 15), padx=20, sticky='ew')
    
    # ==================== CAMERA METHODS ====================
    
    def start_registration_camera(self):
        """Start registration camera"""
        emp_name = self.reg_name_var.get().strip()
        
        if not emp_name:
            messagebox.showerror("Error", "Please enter employee ID/name first!")
            return
        
        if os.path.exists(f"dataset/{emp_name}"):
            response = messagebox.askyesno("Employee Exists", 
                                          f"Employee '{emp_name}' already exists. Do you want to add more photos?")
            if not response:
                return
        
        self.registration_name = emp_name
        self.captured_images = []
        self.registration_camera_running = True
        self.registration_cap = cv2.VideoCapture(0)
        
        # Update UI
        self.reg_start_btn.config(state='disabled')
        self.reg_capture_btn.config(state='normal')
        self.reg_stop_btn.config(state='normal')
        self.reg_name_entry.config(state='disabled')
        self.update_status()
        
        # Clear preview
        for widget in self.preview_frame_inner.winfo_children():
            widget.destroy()
        
        # Start camera thread
        self.reg_camera_thread = threading.Thread(target=self.camera_loop)
        self.reg_camera_thread.daemon = True
        self.reg_camera_thread.start()
    
    def stop_registration_camera(self):
        """Stop registration camera"""
        self.registration_camera_running = False
        if self.registration_cap:
            self.registration_cap.release()
        
        # Update UI
        self.reg_start_btn.config(state='normal')
        self.reg_capture_btn.config(state='disabled')
        self.reg_stop_btn.config(state='disabled')
        self.reg_name_entry.config(state='normal')
        self.reg_camera_label.config(image='', 
                                     text="📹 Registration Camera\n\n"
                                          "1. Enter employee name above\n"
                                          "2. Click 'Start Camera'\n"
                                          "3. Position face in frame\n"
                                          "4. Capture 5 high-quality photos")
        self.update_status()
    
    def camera_loop(self):
        """Registration camera loop with quality feedback"""
        while self.registration_camera_running:
            ret, frame = self.registration_cap.read()
            if not ret:
                break
            
            # Detect face
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            
            # Analyze frame quality
            quality_feedback = self.analyze_registration_quality(frame, face_locations)
            
            # Draw rectangles and quality feedback
            for (top, right, bottom, left) in face_locations:
                # Analyze this specific face
                face_roi = frame[top:bottom, left:right]
                face_quality = self.analyze_face_quality(face_roi)
                
                # Choose color based on quality
                if face_quality == "Good":
                    color = (0, 255, 0)  # Green for good quality
                    text = "Good Quality - Ready to Capture"
                elif face_quality in ["Too Dark", "Too Bright"]:
                    color = (0, 165, 255)  # Orange for lighting issues
                    text = f"{face_quality} - Adjust Lighting"
                else:
                    color = (0, 0, 255)  # Red for other issues
                    text = f"{face_quality} - Please Adjust"
                
                # Draw rectangle around face
                cv2.rectangle(frame, (left, top), (right, bottom), color, 3)
                
                # Draw quality feedback
                cv2.rectangle(frame, (left, top - 35), (right, top), color, cv2.FILLED)
                cv2.putText(frame, text, (left + 6, top - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # If no face detected, show guidance
            if len(face_locations) == 0:
                cv2.putText(frame, quality_feedback, (50, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            
            # Convert and display with dynamic sizing
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Get dynamic size based on camera label size
            try:
                label_width = self.reg_camera_label.winfo_width()
                label_height = self.reg_camera_label.winfo_height()
                
                # Calculate aspect ratio preserving resize
                if label_width > 100 and label_height > 100:  # Valid dimensions
                    aspect_ratio = frame_rgb.shape[1] / frame_rgb.shape[0]
                    
                    # Fit to label size with some padding
                    target_width = min(label_width - 20, 1000)
                    target_height = min(label_height - 20, 750)
                    
                    # Maintain aspect ratio
                    if target_width / aspect_ratio <= target_height:
                        resize_width = target_width
                        resize_height = int(target_width / aspect_ratio)
                    else:
                        resize_height = target_height
                        resize_width = int(target_height * aspect_ratio)
                    
                    frame_resized = cv2.resize(frame_rgb, (resize_width, resize_height))
                else:
                    # Fallback size
                    frame_resized = cv2.resize(frame_rgb, (800, 600))
            except:
                # Fallback size if any error
                frame_resized = cv2.resize(frame_rgb, (800, 600))
            
            img = Image.fromarray(frame_resized)
            imgtk = ImageTk.PhotoImage(image=img)
            
            self.window.after(0, self.update_camera_display, imgtk)
    
    def update_camera_display(self, imgtk):
        """Update camera display"""
        self.reg_camera_label.config(image=imgtk, text="")
        self.reg_camera_label.image = imgtk
    
    def capture_registration_photo(self):
        """Capture photo for registration"""
        if not self.registration_camera_running:
            return
        
        if len(self.captured_images) >= 5:
            messagebox.showinfo("Info", "Maximum 5 photos captured. Click 'Register Employee' to complete.")
            return
        
        ret, frame = self.registration_cap.read()
        if not ret:
            messagebox.showerror("Error", "Failed to capture photo!")
            return
        
        # Check if face is detected
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        
        if len(face_locations) == 0:
            messagebox.showwarning("Warning", "No face detected! Please position your face in the frame.")
            return
        
        if len(face_locations) > 1:
            messagebox.showwarning("Warning", "Multiple faces detected! Please ensure only one person is in frame.")
            return
        
        # Check face quality
        face_roi = frame[face_locations[0][0]:face_locations[0][2], face_locations[0][3]:face_locations[0][1]]
        face_quality = self.analyze_face_quality(face_roi)
        
        if face_quality != "Good":
            response = messagebox.askyesno("Quality Warning", 
                                          f"Face quality is '{face_quality}'. This may affect recognition accuracy.\n\n"
                                          f"Do you want to capture anyway?")
            if not response:
                return
        
        # Save captured image
        self.captured_images.append(frame.copy())
        self.update_status()
        
        # Add preview
        self.add_photo_preview(frame, len(self.captured_images))
        
        # Enable register button if we have enough photos
        if len(self.captured_images) >= 3:
            self.reg_register_btn.config(state='normal')
            self.reg_status_msg.config(text="✅ Ready to register! Click the button below.", 
                                      fg=self.colors['success'])
        else:
            remaining = 3 - len(self.captured_images)
            self.reg_status_msg.config(text=f"📷 Capture {remaining} more photo(s) to enable registration", 
                                      fg=self.colors['warning'])
        
        # Show success message
        messagebox.showinfo("Success", f"Photo {len(self.captured_images)}/5 captured successfully!")
        
        # Auto-stop camera if 5 photos captured
        if len(self.captured_images) >= 5:
            self.stop_registration_camera()
            self.reg_status_msg.config(text="🎉 Maximum photos captured! Ready to register.", 
                                      fg=self.colors['success'])
    
    def add_photo_preview(self, frame, photo_num):
        """Add captured photo to preview panel"""
        # Convert frame for display
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_resized = cv2.resize(frame_rgb, (150, 150))
        img = Image.fromarray(frame_resized)
        imgtk = ImageTk.PhotoImage(image=img)
        
        # Create preview frame
        preview_item = tk.Frame(self.preview_frame_inner, bg=self.colors['white'], 
                               relief='solid', bd=2)
        preview_item.pack(fill='x', pady=5)
        
        # Photo label
        photo_label = tk.Label(preview_item, image=imgtk, bg=self.colors['white'])
        photo_label.image = imgtk  # Keep reference
        photo_label.pack(pady=5)
        
        # Photo number
        tk.Label(preview_item, text=f"Photo {photo_num}/5", 
                font=("Segoe UI", 10, "bold"), 
                bg=self.colors['white'], fg=self.colors['success']).pack(pady=5)
    
    def update_status(self):
        """Update registration status"""
        status = "Running" if self.registration_camera_running else "Stopped"
        color = self.colors['success'] if self.registration_camera_running else self.colors['gray']
        self.reg_status_label.config(
            text=f"📷 Camera: {status} | Photos: {len(self.captured_images)}/5",
            fg=color
        )
    
    def register_new_employee(self):
        """Register new employee"""
        if len(self.captured_images) < 3:
            messagebox.showerror("Error", "Please capture at least 3 photos!")
            return
        
        emp_name = self.registration_name
        
        # Create employee folder
        emp_folder = f"dataset/{emp_name}"
        if not os.path.exists(emp_folder):
            os.makedirs(emp_folder)
        
        # Save captured images
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        for i, img in enumerate(self.captured_images):
            img_path = f"{emp_folder}/{emp_name}_{timestamp}_{i+1}.jpg"
            cv2.imwrite(img_path, img)
        
        # Generate encodings
        try:
            encodings = []
            names = []
            
            for img in self.captured_images:
                rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                face_locations = face_recognition.face_locations(rgb_img)
                
                if len(face_locations) == 1:
                    encoding = face_recognition.face_encodings(rgb_img, face_locations)[0]
                    encodings.append(encoding)
                    names.append(emp_name)
            
            # Load existing encodings
            if os.path.exists("encodings/face_encodings.pkl"):
                existing_data = pickle.load(open("encodings/face_encodings.pkl", "rb"))
                encodings = existing_data["encodings"] + encodings
                names = existing_data["names"] + names
            
            # Save updated encodings
            if not os.path.exists("encodings"):
                os.makedirs("encodings")
            
            data = {"encodings": encodings, "names": names}
            with open("encodings/face_encodings.pkl", "wb") as f:
                pickle.dump(data, f)
            
            # Update parent GUI data
            self.parent_gui.data = data
            
            write_audit_log('REGISTER_EMPLOYEE', emp_name,
                            details=f'{len(self.captured_images)} photos captured')

            # Success message
            messagebox.showinfo("Registration Complete!", 
                              f"🎉 Employee '{emp_name}' registered successfully!\n\n"
                              f"✅ Captured {len(self.captured_images)} high-quality photos\n"
                              f"✅ Generated face encodings\n"
                              f"✅ Ready for attendance marking\n\n"
                              f"The employee can now use the attendance system!")
            
            # Reset and close
            self.reset_registration()
            self.close_window()
            
            # Refresh parent GUI employee list
            if hasattr(self.parent_gui, 'refresh_employee_list'):
                self.parent_gui.refresh_employee_list()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to register employee: {e}")
    
    def reset_registration(self):
        """Reset registration state"""
        self.captured_images = []
        self.registration_name = ""
        self.reg_name_var.set("")
        self.reg_register_btn.config(state='disabled')
        self.reg_status_msg.config(text="📷 Capture at least 3 photos to enable registration", 
                                  fg=self.colors['warning'])
        
        # Clear preview
        for widget in self.preview_frame_inner.winfo_children():
            widget.destroy()
        
        self.update_status()
    
    def close_window(self):
        """Close the registration window"""
        # Stop camera if running
        if self.registration_camera_running:
            self.stop_registration_camera()
        
        # Destroy window
        if self.window:
            self.window.destroy()
            self.window = None
    
    # ==================== QUALITY ANALYSIS METHODS ====================
    
    def analyze_registration_quality(self, frame, face_locations):
        """Analyze frame quality for registration"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        brightness = cv2.mean(gray)[0]
        contrast = cv2.meanStdDev(gray)[1][0][0]
        
        if len(face_locations) == 0:
            if brightness < 50:
                return "Too Dark - Please improve lighting"
            elif brightness > 200:
                return "Too Bright - Please reduce lighting"
            elif contrast < 30:
                return "Low Contrast - Adjust lighting"
            else:
                return "No Face Detected - Position face in frame"
        else:
            return "Face Detected"
    
    def analyze_face_quality(self, face_roi):
        """Analyze face quality for registration"""
        if face_roi.size == 0:
            return "No Face"
        
        gray_face = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
        face_brightness = cv2.mean(gray_face)[0]
        face_contrast = cv2.meanStdDev(gray_face)[1][0][0]
        laplacian_var = cv2.Laplacian(gray_face, cv2.CV_64F).var()
        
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