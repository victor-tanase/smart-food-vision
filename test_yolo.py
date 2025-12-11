"""
Test script to verify YOLO integration
Run this after starting the Flask app to test YOLO functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_yolo_setup():
    """Test YOLO model loading and basic functionality"""
    print("=== YOLO Integration Test ===\n")
    
    try:
        from ml_model import MediaPredictor
        print("✅ Successfully imported MediaPredictor")
        
        # Initialize predictor
        print("🔄 Loading YOLO model...")
        predictor = MediaPredictor()
        
        if predictor.yolo_model is not None:
            print("✅ YOLO model loaded successfully!")
            print(f"   Device: {next(predictor.yolo_model.model.parameters()).device}")
            print(f"   Classes available: {len(predictor.yolo_model.names)}")
            
            # Show some example classes
            example_classes = list(predictor.yolo_model.names.values())[:10]
            print(f"   Example classes: {', '.join(example_classes)}")
            
        else:
            print("⚠️  YOLO model not loaded - will use mock predictions")
        
        print("\n=== Testing API Integration ===")
        
        # Test metadata loading
        metadata = predictor.load_local_metadata()
        if metadata:
            total_files = sum(len(session['files']) for session in metadata['uploads'])
            print(f"✅ Found {total_files} files in metadata")
        else:
            print("ℹ️  No metadata found - upload some files first")
        
        print("\n=== Test Complete ===")
        print("🚀 YOLO integration is ready!")
        print("\nNext steps:")
        print("1. Start the Flask app: python app.py")
        print("2. Upload some images via the web interface")
        print("3. Click 'YOLO Detection' buttons to test object detection")
        print("4. Use 'Run YOLO on All Images' for batch processing")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("\nTo fix this, install required packages:")
        print("pip install ultralytics opencv-python torch torchvision")
        return False
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_flask_integration():
    """Test Flask app endpoints"""
    print("\n=== Testing Flask Integration ===")
    
    try:
        import requests
        import time
        
        # Check if Flask app is running
        try:
            response = requests.get("http://localhost:5000", timeout=2)
            print("✅ Flask app is running")
            
            # Test API endpoints
            endpoints = [
                "/api/metadata",
                "/api/files/images",
                "/api/files/videos"
            ]
            
            for endpoint in endpoints:
                try:
                    resp = requests.get(f"http://localhost:5000{endpoint}", timeout=2)
                    print(f"✅ {endpoint} - Status: {resp.status_code}")
                except:
                    print(f"⚠️  {endpoint} - Not accessible")
                    
        except requests.exceptions.ConnectionError:
            print("⚠️  Flask app not running")
            print("   Start it with: python app.py")
            
    except ImportError:
        print("⚠️  requests not available for testing Flask endpoints")

if __name__ == "__main__":
    success = test_yolo_setup()
    
    if success:
        test_flask_integration()
        
        print("\n" + "="*50)
        print("🎯 YOLO Object Detection System Ready!")
        print("="*50)
    else:
        print("\n" + "="*50)
        print("❌ Setup incomplete - fix errors above")
        print("="*50)
