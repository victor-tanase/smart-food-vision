"""
Example ML Model Integration Script
This script demonstrates how to use the saved file metadata for machine learning predictions
"""

import json
import os
import requests
from PIL import Image
import numpy as np
import cv2
from ultralytics import YOLO
import torch
from datetime import datetime

class MediaPredictor:
    """Advanced class for YOLO-based object detection on uploaded media files"""
    
    def __init__(self, base_url="http://localhost:5000", model_path="yolo11s.pt"):
        self.base_url = base_url
        self.metadata_file = "data/file_metadata.json"
        self.yolo_model = None
        self.model_path = model_path
        self._load_yolo_model()
    
    def _load_yolo_model(self):
        """Load YOLO model for object detection"""
        try:
            print(f"Loading YOLO model: {self.model_path}")
            self.yolo_model = YOLO(self.model_path)
            print("YOLO model loaded successfully!")
            
            # Print model info
            print(f"Model device: {next(self.yolo_model.model.parameters()).device}")
            print(f"Model classes: {len(self.yolo_model.names)} classes")
            
        except Exception as e:
            print(f"Error loading YOLO model: {e}")
            print("Will use mock predictions instead")
            self.yolo_model = None
    
    def load_local_metadata(self):
        """Load metadata from local JSON file"""
        if os.path.exists(self.metadata_file):
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        return None
    
    def get_image_data_from_api(self):
        """Fetch image metadata from the Flask API"""
        try:
            response = requests.get(f"{self.base_url}/api/files/images")
            if response.status_code == 200:
                return response.json()['images']
            return []
        except requests.RequestException as e:
            print(f"API request failed: {e}")
            return []
    
    def prepare_image_for_prediction(self, filename):
        """Prepare a specific image file for ML model prediction"""
        try:
            # First try the API endpoint
            response = requests.get(f"{self.base_url}/api/predict/{filename}")
            if response.status_code == 200:
                return response.json()
        except requests.RequestException:
            pass
        
        # Fallback: check if file exists in uploads folder directly
        upload_path = os.path.join("uploads", filename)
        if os.path.exists(upload_path):
            try:
                # Get image metadata using PIL
                from PIL import Image
                img = Image.open(upload_path)
                width, height = img.size
                mode = img.mode
                
                return {
                    'file_path': upload_path,
                    'filename': filename,
                    'type': 'image',
                    'metadata': {
                        'width': width,
                        'height': height,
                        'mode': mode,
                        'format': img.format or 'JPEG'
                    },
                    'ready_for_prediction': True
                }
            except Exception as e:
                print(f"Error reading image {upload_path}: {e}")
                return None
        
        return None
    
    def load_and_preprocess_image(self, file_path, target_size=(224, 224)):
        """Load and preprocess image for ML model"""
        try:
            # Load image
            img = Image.open(file_path)
            
            # Convert to RGB if necessary
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Resize to target size
            img = img.resize(target_size)
            
            # Convert to numpy array and normalize
            img_array = np.array(img) / 255.0
            
            # Add batch dimension
            img_array = np.expand_dims(img_array, axis=0)
            
            return img_array
        except Exception as e:
            print(f"Error preprocessing image {file_path}: {e}")
            return None
    
    def predict_yolo_objects(self, filename, confidence_threshold=0.5, save_annotated=True):
        """Run YOLO object detection on an image"""
        # Get file metadata
        file_data = self.prepare_image_for_prediction(filename)
        
        if not file_data:
            return {"error": "Could not prepare file for prediction"}
        
        file_path = file_data['file_path']
        metadata = file_data['metadata']
        
        try:
            if self.yolo_model is None:
                return self._mock_yolo_prediction(filename, metadata)
            
            # Run YOLO inference
            results = self.yolo_model(file_path, conf=confidence_threshold)
            
            # Process results
            detections = []
            annotated_image = None
            
            for result in results:
                # Get detection boxes and information
                boxes = result.boxes
                
                if boxes is not None:
                    for i, box in enumerate(boxes):
                        # Get box coordinates
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = float(box.conf[0].cpu().numpy())
                        class_id = int(box.cls[0].cpu().numpy())
                        class_name = self.yolo_model.names[class_id]
                        
                        detection = {
                            "object_id": i + 1,
                            "class_name": class_name,
                            "class_id": class_id,
                            "confidence": round(confidence, 3),
                            "bbox": {
                                "x1": float(x1), "y1": float(y1),
                                "x2": float(x2), "y2": float(y2),
                                "width": float(x2 - x1),
                                "height": float(y2 - y1)
                            },
                            "center": {
                                "x": float((x1 + x2) / 2),
                                "y": float((y1 + y2) / 2)
                            }
                        }
                        detections.append(detection)
                
                # Get annotated image
                if save_annotated:
                    annotated_image = result.plot()
            
            # Save annotated image if requested
            annotated_path = None
            if save_annotated and annotated_image is not None:
                # Add timestamp to avoid caching issues
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                base_name = os.path.splitext(filename)[0]
                ext = os.path.splitext(filename)[1]
                annotated_filename = f"annotated_{base_name}_{timestamp}{ext}"
                annotated_path = os.path.join('static', annotated_filename)
                cv2.imwrite(annotated_path, annotated_image)
            
            # Compile results
            prediction_results = {
                "filename": filename,
                "model_used": "YOLO Best Model",
                "confidence_threshold": confidence_threshold,
                "total_objects_detected": len(detections),
                "image_info": {
                    "dimensions": f"{metadata.get('width', 0)}x{metadata.get('height', 0)}",
                    "format": metadata.get('format', 'unknown'),
                    "aspect_ratio": metadata.get('aspect_ratio', 0)
                },
                "detections": detections,
                "annotated_image_path": annotated_path,
                "object_summary": self._create_object_summary(detections)
            }
            
            return prediction_results
            
        except Exception as e:
            print(f"Error during YOLO prediction: {e}")
            return {"error": f"YOLO prediction failed: {str(e)}"}
    
    def _create_object_summary(self, detections):
        """Create a summary of detected objects"""
        object_counts = {}
        high_confidence_objects = []
        
        for detection in detections:
            class_name = detection['class_name']
            confidence = detection['confidence']
            
            # Count objects
            if class_name in object_counts:
                object_counts[class_name] += 1
            else:
                object_counts[class_name] = 1
            
            # Track high confidence detections
            if confidence > 0.8:
                high_confidence_objects.append({
                    'class': class_name,
                    'confidence': confidence
                })
        
        return {
            "object_counts": object_counts,
            "high_confidence_detections": high_confidence_objects,
            "dominant_objects": sorted(object_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        }
    
    def _mock_yolo_prediction(self, filename, metadata):
        """Fallback mock prediction when YOLO model isn't available"""
        return {
            "filename": filename,
            "model_used": "Mock YOLO (model not loaded)",
            "error": "YOLO model not available - using mock data",
            "total_objects_detected": 2,
            "detections": [
                {
                    "object_id": 1,
                    "class_name": "person",
                    "confidence": 0.85,
                    "bbox": {"x1": 100, "y1": 150, "x2": 300, "y2": 450}
                },
                {
                    "object_id": 2,
                    "class_name": "car",
                    "confidence": 0.72,
                    "bbox": {"x1": 350, "y1": 200, "x2": 600, "y2": 400}
                }
            ]
        }

    def predict_image_content(self, filename):
        """Legacy prediction function - now calls YOLO"""
        return self.predict_yolo_objects(filename)
    
    def _mock_category_prediction(self, metadata):
        """Mock prediction logic based on image metadata"""
        width = metadata.get('width', 0)
        height = metadata.get('height', 0)
        aspect_ratio = metadata.get('aspect_ratio', 1)
        
        if aspect_ratio > 1.5:
            return "landscape/panorama"
        elif aspect_ratio < 0.7:
            return "portrait/vertical"
        elif width > 1000 and height > 1000:
            return "high_resolution_photo"
        else:
            return "standard_photo"
    
    def batch_predict_all_images(self, confidence_threshold=0.5):
        """Run YOLO predictions on all uploaded images"""
        # Get all image files
        images = self.get_image_data_from_api()
        
        results = []
        print(f"Processing {len(images)} images with YOLO...")
        
        for i, img_data in enumerate(images, 1):
            filename = img_data['filename']
            print(f"Processing {i}/{len(images)}: {filename}")
            
            prediction = self.predict_yolo_objects(filename, confidence_threshold)
            results.append(prediction)
        
        # Create batch summary
        batch_summary = self._create_batch_summary(results)
        
        return {
            "batch_results": results,
            "batch_summary": batch_summary,
            "total_images_processed": len(images),
            "model_info": {
                "model_type": "YOLOv8",
                "confidence_threshold": confidence_threshold,
                "available": self.yolo_model is not None
            }
        }
    
    def _create_batch_summary(self, results):
        """Create summary statistics for batch processing"""
        total_objects = 0
        all_classes = {}
        successful_predictions = 0
        
        for result in results:
            if "error" not in result:
                successful_predictions += 1
                total_objects += result.get("total_objects_detected", 0)
                
                # Count all detected classes
                for detection in result.get("detections", []):
                    class_name = detection.get("class_name", "unknown")
                    if class_name in all_classes:
                        all_classes[class_name] += 1
                    else:
                        all_classes[class_name] = 1
        
        return {
            "successful_predictions": successful_predictions,
            "failed_predictions": len(results) - successful_predictions,
            "total_objects_detected": total_objects,
            "average_objects_per_image": round(total_objects / max(successful_predictions, 1), 2),
            "detected_classes": all_classes,
            "most_common_objects": sorted(all_classes.items(), key=lambda x: x[1], reverse=True)[:5]
        }
    
    def detect_objects_in_realtime(self, confidence_threshold=0.5):
        """Monitor uploaded folder for new images and run detection"""
        processed_files = set()
        
        print("Starting real-time object detection monitoring...")
        print("Upload images through the web interface to see detections!")
        
        while True:
            try:
                # Get current images
                images = self.get_image_data_from_api()
                
                # Process new images
                for img_data in images:
                    filename = img_data['filename']
                    if filename not in processed_files:
                        print(f"\n🔍 New image detected: {filename}")
                        result = self.predict_yolo_objects(filename, confidence_threshold)
                        
                        if "error" not in result:
                            objects = result['total_objects_detected']
                            print(f"   ✅ Found {objects} objects")
                            
                            # Print top detections
                            for det in result['detections'][:3]:
                                print(f"   - {det['class_name']}: {det['confidence']:.2f}")
                        else:
                            print(f"   ❌ Error: {result.get('error', 'Unknown')}")
                        
                        processed_files.add(filename)
                
                # Wait before checking again
                import time
                time.sleep(5)
                
            except KeyboardInterrupt:
                print("\n👋 Real-time monitoring stopped")
                break
            except Exception as e:
                print(f"Error in real-time monitoring: {e}")
                break
    
    def get_training_data_summary(self):
        """Get summary of available data for model training"""
        metadata = self.load_local_metadata()
        
        if not metadata:
            return {"error": "No metadata found"}
        
        summary = {
            "total_upload_sessions": len(metadata['uploads']),
            "total_files": 0,
            "image_count": 0,
            "video_count": 0,
            "image_formats": set(),
            "video_formats": set(),
            "size_distribution": []
        }
        
        for session in metadata['uploads']:
            summary["total_files"] += len(session['files'])
            for file_data in session['files']:
                if file_data['type'] == 'image':
                    summary["image_count"] += 1
                    summary["image_formats"].add(file_data.get('format', 'unknown'))
                    summary["size_distribution"].append({
                        "width": file_data.get('width', 0),
                        "height": file_data.get('height', 0),
                        "total_pixels": file_data.get('total_pixels', 0)
                    })
                elif file_data['type'] == 'video':
                    summary["video_count"] += 1
                    summary["video_formats"].add(file_data.get('file_extension', 'unknown'))
        
        summary["image_formats"] = list(summary["image_formats"])
        summary["video_formats"] = list(summary["video_formats"])
        
        return summary

# YOLO Model Usage Examples
if __name__ == "__main__":
    print("=== YOLO Object Detection System ===\n")
    
    # Initialize predictor with YOLO
    predictor = MediaPredictor(model_path="yolov8n.pt")  # You can use yolov8s.pt, yolov8m.pt, yolov8l.pt, yolov8x.pt for better accuracy
    
    print("1. System Status:")
    print(f"   YOLO Model Loaded: {predictor.yolo_model is not None}")
    if predictor.yolo_model:
        print(f"   Device: {next(predictor.yolo_model.model.parameters()).device}")
        print(f"   Classes: {len(predictor.yolo_model.names)}")
    
    # Get training data summary
    print("\n2. Training Data Summary:")
    summary = predictor.get_training_data_summary()
    for key, value in summary.items():
        print(f"   {key}: {value}")
    
    print("\n3. Available Images for Object Detection:")
    images = predictor.get_image_data_from_api()
    
    if not images:
        print("   No images found. Upload some images through the web interface first!")
    else:
        for img in images[:3]:  # Show first 3 images
            print(f"   - {img['filename']} ({img.get('width', 0)}x{img.get('height', 0)})")
        
        # Run YOLO detection on first image
        if images:
            first_image = images[0]['filename']
            print(f"\n4. YOLO Object Detection for '{first_image}':")
            
            prediction = predictor.predict_yolo_objects(first_image, confidence_threshold=0.5)
            
            if "error" not in prediction:
                print(f"   Objects detected: {prediction['total_objects_detected']}")
                print(f"   Model used: {prediction['model_used']}")
                
                # Show detected objects
                for i, detection in enumerate(prediction['detections'][:5], 1):
                    print(f"   {i}. {detection['class_name']} (confidence: {detection['confidence']:.2f})")
                
                # Show object summary
                if prediction.get('object_summary'):
                    print(f"\n   Object Summary:")
                    for obj, count in prediction['object_summary']['object_counts'].items():
                        print(f"   - {obj}: {count}")
                
                if prediction.get('annotated_image_path'):
                    print(f"\n   📸 Annotated image saved: {prediction['annotated_image_path']}")
            else:
                print(f"   Error: {prediction['error']}")
        
        # Option to run batch processing
        print(f"\n5. Batch Processing Options:")
        print("   To run detection on all images, uncomment the following lines:")
        print("   # batch_results = predictor.batch_predict_all_images(confidence_threshold=0.5)")
        print("   # print(batch_results['batch_summary'])")
        
        print("\n6. Real-time Monitoring:")
        print("   To start real-time monitoring, uncomment:")
        print("   # predictor.detect_objects_in_realtime(confidence_threshold=0.5)")
    
    print("\n=== Available YOLO Models ===")
    print("You can change the model for better accuracy:")
    print("- yolov8n.pt (nano - fastest, least accurate)")
    print("- yolov8s.pt (small)")
    print("- yolov8m.pt (medium)")
    print("- yolov8l.pt (large)")
    print("- yolov8x.pt (extra large - slowest, most accurate)")
    
    print("\n=== YOLO Integration Complete ===")
    print("Upload images through the web interface and run detection!")
