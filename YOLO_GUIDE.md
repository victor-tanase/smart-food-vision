# 🎯 YOLO Object Detection Integration Guide

This document explains how to use the YOLO (You Only Look Once) object detection system integrated into your Flask media upload application.

## 🚀 **What's New**

Your Flask app now includes:
- **Real-time YOLO object detection** on uploaded images
- **Batch processing** for multiple images
- **Interactive web interface** with detection results
- **RESTful API** for programmatic access
- **Annotated image generation** with bounding boxes

## 📋 **Prerequisites**

Make sure you have installed all required packages:
```bash
pip install -r requirements.txt
```

Key packages installed:
- `ultralytics` - YOLO implementation
- `opencv-python` - Image processing
- `torch` - Deep learning framework
- `torchvision` - Computer vision utilities

## 🎮 **How to Use**

### 1. **Start the Application**
```bash
python app.py
```

### 2. **Upload Images**
- Open `http://localhost:5000` in your browser
- Upload 1-3 images using the file upload form
- Supported formats: PNG, JPG, JPEG, GIF, BMP, WebP

### 3. **Run Object Detection**

#### **Single Image Detection:**
- Click the **🎯 YOLO Detection** button next to any uploaded image
- Adjust confidence threshold using the slider (0.1 - 1.0)
- View results including:
  - Detected objects and confidence scores
  - Object counts and summary
  - Link to annotated image with bounding boxes

#### **Batch Processing:**
- Use **🚀 Run YOLO on All Images** for batch detection
- Get comprehensive statistics across all images
- View most common objects detected

## 🔧 **YOLO Models Available**

The system supports different YOLO models for various accuracy/speed trade-offs:

| Model | Size | Speed | Accuracy | Best For |
|-------|------|-------|----------|----------|
| `yolov8n.pt` | 6MB | Fastest | Basic | Real-time, testing |
| `yolov8s.pt` | 22MB | Fast | Good | General use |
| `yolov8m.pt` | 52MB | Medium | Better | Balanced |
| `yolov8l.pt` | 87MB | Slow | High | Accuracy priority |
| `yolov8x.pt` | 136MB | Slowest | Highest | Maximum accuracy |

**To change models**, edit `ml_model.py`:
```python
predictor = MediaPredictor(model_path="yolov8s.pt")  # Use small model
```

## 📊 **Detected Object Classes**

YOLO can detect 80 different object classes including:
- **People & Animals**: person, cat, dog, horse, cow, etc.
- **Vehicles**: car, truck, bus, motorcycle, bicycle, etc.
- **Objects**: bottle, chair, laptop, phone, book, etc.
- **Food**: apple, banana, pizza, donut, etc.

[Full list of 80 classes available in COCO dataset]

## 🌐 **API Endpoints**

### **YOLO-Specific Endpoints:**

```http
GET /api/yolo/detect/<filename>?confidence=0.5
```
Run YOLO detection on a specific image.

**Response:**
```json
{
  "filename": "example.jpg",
  "model_used": "YOLOv8",
  "total_objects_detected": 3,
  "detections": [
    {
      "object_id": 1,
      "class_name": "person",
      "confidence": 0.85,
      "bbox": {"x1": 100, "y1": 150, "x2": 300, "y2": 450}
    }
  ],
  "object_summary": {
    "object_counts": {"person": 2, "car": 1}
  }
}
```

```http
GET /api/yolo/batch?confidence=0.5
```
Run YOLO detection on all uploaded images.

**Response:**
```json
{
  "batch_summary": {
    "successful_predictions": 5,
    "total_objects_detected": 23,
    "average_objects_per_image": 4.6,
    "most_common_objects": [["person", 8], ["car", 5]]
  },
  "batch_results": [...]
}
```

## 💻 **Programmatic Usage**

### **Python Integration:**

```python
from ml_model import MediaPredictor

# Initialize predictor
predictor = MediaPredictor()

# Detect objects in a specific image
result = predictor.predict_yolo_objects(
    filename="my_image.jpg", 
    confidence_threshold=0.5
)

# Process all images
batch_results = predictor.batch_predict_all_images(confidence_threshold=0.6)

# Real-time monitoring
predictor.detect_objects_in_realtime(confidence_threshold=0.5)
```

### **API Integration:**

```python
import requests

# Single detection
response = requests.get("http://localhost:5000/api/yolo/detect/image.jpg?confidence=0.5")
detection_data = response.json()

# Batch detection
response = requests.get("http://localhost:5000/api/yolo/batch?confidence=0.6")
batch_data = response.json()
```

## 📁 **File Structure**

```
ai-project/
├── app.py                    # Enhanced Flask app with YOLO endpoints
├── ml_model.py              # YOLO integration and prediction logic
├── test_yolo.py             # Test script for YOLO functionality
├── requirements.txt         # Updated with YOLO dependencies
├── data/
│   └── file_metadata.json   # Metadata storage
├── static/                  # Uploaded files and annotated images
│   ├── uploaded_image.jpg
│   └── annotated_uploaded_image.jpg
└── templates/
    └── index.html          # Enhanced UI with YOLO controls
```

## 🎯 **Detection Results**

### **What You Get:**
1. **Bounding Boxes**: Exact coordinates of detected objects
2. **Confidence Scores**: How certain the model is (0.0-1.0)
3. **Object Classes**: What type of object was detected
4. **Annotated Images**: Visual representation with drawn boxes
5. **Statistics**: Counts, summaries, and batch analytics

### **Example Output:**
```
🎯 Detection Results for 'family_photo.jpg':
├── 👤 person (confidence: 0.92)
├── 👤 person (confidence: 0.87)
├── 🐕 dog (confidence: 0.76)
└── 📱 cell phone (confidence: 0.64)

📊 Summary: 2 people, 1 dog, 1 cell phone
📸 Annotated image: static/annotated_family_photo.jpg
```

## ⚡ **Performance Tips**

1. **Use appropriate model size** for your use case
2. **Adjust confidence threshold** based on accuracy needs
3. **Process images in batches** for efficiency
4. **GPU acceleration** available if CUDA is installed
5. **Image size** affects processing time (larger = slower)

## 🐛 **Troubleshooting**

### **Model Not Loading:**
```bash
# Test YOLO installation
python test_yolo.py
```

### **API Errors:**
- Ensure Flask app is running: `python app.py`
- Check file exists in `static/` directory
- Verify image format is supported

### **Performance Issues:**
- Use smaller YOLO model (`yolov8n.pt`)
- Resize large images before upload
- Lower confidence threshold for faster processing

## 🔮 **Advanced Features**

### **Custom Training:**
```python
# Train on custom dataset
model = YOLO('yolov8n.pt')
model.train(data='custom_dataset.yaml', epochs=100)
```

### **Real-time Video:**
```python
# Process video files (future enhancement)
predictor.predict_video_objects('video.mp4')
```

### **Custom Classes:**
Filter for specific object types:
```python
# Only detect people and vehicles
results = predictor.predict_yolo_objects(
    'image.jpg', 
    classes=[0, 2, 3, 5, 7]  # person, car, motorcycle, bus, truck
)
```

## 📚 **Learn More**

- [Ultralytics YOLOv8 Documentation](https://docs.ultralytics.com/)
- [YOLO Paper](https://arxiv.org/abs/1506.02640)
- [COCO Dataset Classes](https://cocodataset.org/)

---

**🎉 Your YOLO object detection system is now ready to use!**

Start by uploading some images and clicking the "🎯 YOLO Detection" buttons to see the magic happen!
