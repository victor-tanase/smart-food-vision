"""
Test YOLO detection with annotated image display
"""

from ml_model import MediaPredictor

def test_yolo_detection():
    print("=== Testing YOLO Detection with Annotated Images ===\n")
    
    try:
        predictor = MediaPredictor()
        
        # Get available images
        images = predictor.get_image_data_from_api()
        
        if not images:
            print("No images found. Upload some images first!")
            return
        
        # Test detection on first image
        filename = images[0]['filename']
        print(f"Testing detection on: {filename}")
        
        result = predictor.predict_yolo_objects(filename, confidence_threshold=0.5)
        
        if "error" not in result:
            print(f"✅ Detection successful!")
            print(f"   Objects found: {result.get('total_objects_detected', 0)}")
            print(f"   Model used: {result.get('model_used', 'Unknown')}")
            print(f"   Annotated image: {result.get('annotated_image_path', 'None')}")
            
            # Show detected objects
            detections = result.get('detections', [])
            if detections:
                print(f"   Detected objects:")
                for i, detection in enumerate(detections[:5], 1):
                    name = detection.get('class_name', 'unknown')
                    conf = detection.get('confidence', 0)
                    bbox = detection.get('bbox', {})
                    print(f"     {i}. {name} (confidence: {conf:.2f}) - size: {bbox.get('width', 0):.0f}x{bbox.get('height', 0):.0f}")
            else:
                print("   No objects detected")
            
            # Check if annotated image exists
            annotated_path = result.get('annotated_image_path')
            if annotated_path:
                import os
                if os.path.exists(annotated_path):
                    print(f"   📸 Annotated image saved successfully at: {annotated_path}")
                else:
                    print(f"   ⚠️  Annotated image path exists in result but file not found")
            
        else:
            print(f"❌ Detection failed: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_yolo_detection()
