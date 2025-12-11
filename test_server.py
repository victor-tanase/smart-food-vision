"""
Diagnostic script to test the Flask server and YOLO detection
Run this AFTER starting the Flask server (python app.py)
"""
import requests
import json

BASE_URL = "http://localhost:5000"

print("=" * 60)
print("🔍 FLASK SERVER DIAGNOSTIC TEST")
print("=" * 60)

# Test 1: Check if server is running
print("\n📡 Test 1: Checking if Flask server is running...")
try:
    response = requests.get(f"{BASE_URL}/api/metadata", timeout=5)
    print(f"✅ Server is running! Status: {response.status_code}")
except requests.exceptions.ConnectionError:
    print("❌ Cannot connect to Flask server!")
    print("💡 Make sure to run 'python app.py' first")
    exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    exit(1)

# Test 2: Check metadata
print("\n📊 Test 2: Checking metadata...")
try:
    response = requests.get(f"{BASE_URL}/api/metadata")
    data = response.json()
    print(f"✅ Metadata retrieved")
    print(f"📁 Total upload sessions: {len(data.get('uploads', []))}")
    
    # Count images
    image_count = 0
    for session in data.get('uploads', []):
        for file_data in session.get('files', []):
            if file_data.get('type') == 'image':
                image_count += 1
                print(f"   📷 Found image: {file_data.get('filename')}")
    
    if image_count == 0:
        print("⚠️ No images uploaded yet!")
        print("💡 Upload some images first through the web interface")
        exit(0)
        
except Exception as e:
    print(f"❌ Error: {e}")

# Test 3: List files in static directory
print("\n📂 Test 3: Checking static directory...")
import os
if os.path.exists('static'):
    files = [f for f in os.listdir('static') if not f.endswith('.css')]
    print(f"✅ Found {len(files)} files in static/")
    for f in files[:5]:  # Show first 5
        print(f"   📄 {f}")
    if len(files) > 5:
        print(f"   ... and {len(files) - 5} more")
else:
    print("❌ static/ directory not found!")

# Test 4: Try YOLO detection if we have images
print("\n🎯 Test 4: Testing YOLO detection...")
try:
    response = requests.get(f"{BASE_URL}/api/files/images")
    images_data = response.json()
    images = images_data.get('images', [])
    
    if not images:
        print("⚠️ No images found in metadata")
    else:
        # Try detection on first image
        test_image = images[0]['filename']
        print(f"🔍 Testing detection on: {test_image}")
        
        response = requests.get(f"{BASE_URL}/api/yolo/detect/{test_image}?confidence=0.5", timeout=30)
        print(f"📡 Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if 'error' in result:
                print(f"❌ YOLO Error: {result['error']}")
                print(f"   Message: {result.get('message', 'N/A')}")
                if 'details' in result:
                    print(f"   Details: {result['details'][:200]}...")
            else:
                print(f"✅ YOLO detection successful!")
                print(f"🎯 Objects detected: {result.get('total_objects_detected', 0)}")
                print(f"🤖 Model used: {result.get('model_used', 'N/A')}")
                print(f"📊 Confidence threshold: {result.get('confidence_threshold', 'N/A')}")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"   Response: {response.text[:200]}")
            
except requests.exceptions.Timeout:
    print("❌ Request timeout! Model might be loading or processing...")
except Exception as e:
    print(f"❌ Error during YOLO test: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("🎯 DIAGNOSTIC COMPLETE")
print("=" * 60)
