"""
Test script to verify best.pt model loads correctly
"""
import os
import sys

print("=" * 60)
print("🔍 TESTING MODEL LOADING")
print("=" * 60)

# Check current directory
print(f"\n📂 Current directory: {os.getcwd()}")

# Check if best.pt exists
best_pt_exists = os.path.exists('best.pt')
print(f"📁 best.pt exists: {best_pt_exists}")

if best_pt_exists:
    file_size = os.path.getsize('best.pt')
    print(f"💾 best.pt size: {file_size:,} bytes ({file_size / 1024 / 1024:.2f} MB)")

# Try to import ultralytics
print("\n🔧 Checking ultralytics...")
try:
    from ultralytics import YOLO
    print("✅ ultralytics imported successfully")
except ImportError as e:
    print(f"❌ ultralytics import failed: {e}")
    print("💡 Install with: pip install ultralytics")
    sys.exit(1)

# Try to load the model
print("\n🤖 Loading YOLO model...")
try:
    model = YOLO('best.pt')
    print("✅ Model loaded successfully!")
    print(f"📊 Model classes: {len(model.names)}")
    print(f"📋 Class names: {list(model.names.values())}")
    
    # Check device
    import torch
    device = next(model.model.parameters()).device
    print(f"🖥️ Model device: {device}")
    print(f"🎮 CUDA available: {torch.cuda.is_available()}")
    
except Exception as e:
    print(f"❌ Model loading failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Try to import MediaPredictor
print("\n🔧 Testing MediaPredictor...")
try:
    from ml_model import MediaPredictor
    print("✅ MediaPredictor imported successfully")
    
    predictor = MediaPredictor()
    print(f"✅ MediaPredictor initialized")
    print(f"🤖 Model loaded in predictor: {predictor.yolo_model is not None}")
    
except Exception as e:
    print(f"❌ MediaPredictor failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("✅ ALL TESTS COMPLETED")
print("=" * 60)
