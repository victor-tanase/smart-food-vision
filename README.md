# Smart Food Vision

Smart Food Vision is a computer vision project that uses YOLO11 to detect food in photos of a refrigerator. We built the prototype to turn detections into a digital inventory and help reduce household food waste.

I worked on the project in a four-person team in December 2025 as part of the **AI in Entrepreneurship Education Programme**, involving Junior Achievement Romania.

## Credits

The original project files in this repository were created and published by my teammate [bagae](https://github.com/bagae). This fork preserves those files and their commit history. [Original repository](https://github.com/bagae/Proiect-AI)

## Run the prototype

With Python installed, run these commands from the repository directory.

```bash
python -m pip install -r requirements.txt
python app.py
```

Open [http://localhost:5000](http://localhost:5000) and upload a photo to try object detection. The application defaults to `yolo11s.pt`. The original `best.pt` checkpoint is also included in the repository.

For more details, see the original [YOLO integration guide](YOLO_GUIDE.md).
