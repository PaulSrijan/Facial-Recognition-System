"""
Setup script for liveness detection
Downloads the required dlib shape predictor file
"""

import os
import urllib.request
import bz2
import shutil

def download_shape_predictor():
    """Download and extract shape predictor file"""
    
    predictor_url = "http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2"
    predictor_file = "shape_predictor_68_face_landmarks.dat"
    compressed_file = "shape_predictor_68_face_landmarks.dat.bz2"
    
    if os.path.exists(predictor_file):
        print("✅ Shape predictor already exists!")
        return True
    
    try:
        print("📥 Downloading shape predictor file...")
        print("⚠️  This is a 99MB file, please wait...")
        
        # Download compressed file
        urllib.request.urlretrieve(predictor_url, compressed_file)
        print("✅ Download completed!")
        
        print("📦 Extracting file...")
        # Extract bz2 file
        with bz2.BZ2File(compressed_file, 'rb') as source:
            with open(predictor_file, 'wb') as target:
                shutil.copyfileobj(source, target)
        
        # Remove compressed file
        os.remove(compressed_file)
        
        print("✅ Setup completed! Liveness detection is now available.")
        return True
        
    except Exception as e:
        print(f"❌ Error downloading shape predictor: {e}")
        print("🔧 Manual setup required:")
        print("1. Download: http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2")
        print("2. Extract the .dat file to the project root")
        print("3. Rename to: shape_predictor_68_face_landmarks.dat")
        return False

if __name__ == "__main__":
    print("🚀 Setting up liveness detection...")
    success = download_shape_predictor()
    
    if success:
        print("\n🎉 Liveness detection setup complete!")
        print("👁️  The system can now detect blinks to prevent spoofing attacks")
    else:
        print("\n⚠️  Manual setup required for full functionality")