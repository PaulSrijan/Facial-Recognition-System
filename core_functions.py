import face_recognition
import pickle
import threading
import os
import tkinter as tk
from tkinter import ttk, messagebox

class EncodingGenerator:
    """Handles face encoding generation from dataset"""
    
    def __init__(self, gui):
        self.gui = gui
    
    def generate(self):
        """Generate face encodings from dataset"""
        try:
            # Show progress dialog
            progress_window = tk.Toplevel(self.gui.root)
            progress_window.title("Generating Encodings")
            progress_window.geometry("300x100")
            progress_window.transient(self.gui.root)
            progress_window.grab_set()
            
            tk.Label(progress_window, text="Generating face encodings...", 
                    font=("Arial", 12)).pack(pady=20)
            
            progress_bar = ttk.Progressbar(progress_window, mode='indeterminate')
            progress_bar.pack(pady=10, padx=20, fill='x')
            progress_bar.start()
            
            def generate_encodings():
                dataset_path = "dataset"
                encodings = []
                names = []
                
                if os.path.exists(dataset_path):
                    for emp_id in os.listdir(dataset_path):
                        emp_folder = os.path.join(dataset_path, emp_id)
                        if os.path.isdir(emp_folder):
                            for image_name in os.listdir(emp_folder):
                                if image_name.lower().endswith(('.jpg', '.jpeg', '.png')):
                                    img_path = os.path.join(emp_folder, image_name)
                                    
                                    try:
                                        image = face_recognition.load_image_file(img_path)
                                        face_locations = face_recognition.face_locations(image)
                                        
                                        if len(face_locations) == 1:
                                            encoding = face_recognition.face_encodings(image)[0]
                                            encodings.append(encoding)
                                            names.append(emp_id)
                                    except Exception as e:
                                        print(f"Error processing {img_path}: {e}")
                                        continue
                
                # Save encodings
                if not os.path.exists("encodings"):
                    os.makedirs("encodings")
                
                data = {"encodings": encodings, "names": names}
                with open("encodings/face_encodings.pkl", "wb") as f:
                    pickle.dump(data, f)
                
                # Update GUI data
                self.gui.data = data
                
                # Close progress window and show success
                progress_window.destroy()
                messagebox.showinfo("Success", f"Generated encodings for {len(names)} faces from {len(set(names))} employees")
            
            # Run in thread
            thread = threading.Thread(target=generate_encodings)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate encodings: {e}")