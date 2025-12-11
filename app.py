from flask import Flask, render_template, request, redirect, url_for, jsonify
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
from PIL import Image
import mimetypes

app = Flask(__name__)

# Add CORS headers to all responses
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response
app.config['UPLOAD_FOLDER'] = 'uploads/'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('static', exist_ok=True)

# Create data directory for storing file metadata
DATA_FOLDER = 'data/'
os.makedirs(DATA_FOLDER, exist_ok=True)
METADATA_FILE = os.path.join(DATA_FOLDER, 'file_metadata.json')

# Allowed file extensions
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm', 'mkv'}
ALLOWED_EXTENSIONS = ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS

def cleanup_on_startup():
    """Clean up all files and metadata on application startup"""
    try:
        print("🧹 Curățare fișiere din sesiunea anterioară...")
        
        # Șterge fișierele din static (păstrează doar CSS)
        if os.path.exists('static'):
            for filename in os.listdir('static'):
                file_path = os.path.join('static', filename)
                if os.path.isfile(file_path) and not filename.endswith('.css'):
                    try:
                        os.remove(file_path)
                        print(f"   ✅ Șters: {filename}")
                    except Exception as e:
                        print(f"   ❌ Nu s-a putut șterge {filename}: {e}")
        
        # Șterge fișierele din uploads
        if os.path.exists('uploads'):
            for filename in os.listdir('uploads'):
                file_path = os.path.join('uploads', filename)
                if os.path.isfile(file_path):
                    try:
                        os.remove(file_path)
                        print(f"   ✅ Șters: {filename}")
                    except Exception as e:
                        print(f"   ❌ Nu s-a putut șterge {filename}: {e}")
        
        # Curăță metadata
        try:
            with open(METADATA_FILE, 'w', encoding='utf-8') as f:
                json.dump({'uploads': []}, f, indent=2)
            print(f"   ✅ Metadata curățată")
        except Exception as e:
            print(f"   ❌ Nu s-a putut curăța metadata: {e}")
        
        print("🎯 Curățare completă! Sesiune nouă începută.")
        
    except Exception as e:
        print(f"❌ Curățarea la startup a eșuat: {e}")

# Rulează curățarea la pornire - COMENTAT pentru a păstra fișierele
# cleanup_on_startup()

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_type(filename):
    if '.' in filename:
        extension = filename.rsplit('.', 1)[1].lower()
        if extension in ALLOWED_IMAGE_EXTENSIONS:
            return 'image'
        elif extension in ALLOWED_VIDEO_EXTENSIONS:
            return 'video'
    return 'unknown'

def extract_image_metadata(file_path):
    """Extract metadata from image files for ML model input"""
    try:
        with Image.open(file_path) as img:
            return {
                'width': img.width,
                'height': img.height,
                'mode': img.mode,
                'format': img.format,
                'has_transparency': img.mode in ('RGBA', 'LA') or 'transparency' in img.info,
                'aspect_ratio': round(img.width / img.height, 2),
                'total_pixels': img.width * img.height
            }
    except Exception as e:
        print(f"Error extracting image metadata: {e}")
        return {}

def extract_video_metadata(file_path):
    """Extract basic metadata from video files"""
    try:
        file_size = os.path.getsize(file_path)
        return {
            'file_size_mb': round(file_size / (1024 * 1024), 2),
            'file_extension': os.path.splitext(file_path)[1].lower()
        }
    except Exception as e:
        print(f"Error extracting video metadata: {e}")
        return {}

def save_file_metadata(files_data):
    """Save file metadata to JSON file for ML model consumption"""
    try:
        # Load existing data
        if os.path.exists(METADATA_FILE):
            with open(METADATA_FILE, 'r') as f:
                existing_data = json.load(f)
        else:
            existing_data = {'uploads': []}
        
        # Add new upload session
        upload_session = {
            'timestamp': datetime.now().isoformat(),
            'session_id': len(existing_data['uploads']) + 1,
            'files': files_data
        }
        
        existing_data['uploads'].append(upload_session)
        
        # Save updated data
        with open(METADATA_FILE, 'w') as f:
            json.dump(existing_data, f, indent=2)
            
        return upload_session['session_id']
    except Exception as e:
        print(f"Error saving metadata: {e}")
        return None

def load_all_metadata():
    """Load all file metadata for ML model training/prediction"""
    try:
        if os.path.exists(METADATA_FILE):
            with open(METADATA_FILE, 'r') as f:
                return json.load(f)
        return {'uploads': []}
    except Exception as e:
        print(f"Error loading metadata: {e}")
        return {'uploads': []}

@app.route('/', methods=['GET'])
def index():
    # Load recent uploads for display
    metadata = load_all_metadata()
    recent_files = []
    if metadata['uploads']:
        # Get files from the last 3 upload sessions
        recent_sessions = metadata['uploads'][-3:]
        for session in recent_sessions:
            recent_files.extend(session['files'])
    
    return render_template("index.html", filename=None, file_count=len(recent_files), files_data=recent_files)

@app.route('/upload', methods=['POST'])
def upload():
    files = request.files.getlist('files')

    if len(files) == 0:
        return redirect(url_for('index'))

    if len(files) > 3:
        return render_template("index.html", 
                             error="Eroare: Poți încărca maxim 3 fișiere odată.",
                             file_count=0, files_data=[])

    files_data = []
    invalid_files = []

    for file in files:
        if file.filename == '':
            continue
            
        if not allowed_file(file.filename):
            invalid_files.append(file.filename)
            continue

        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        try:
            print(f"💾 Salvez fișierul: {filename}")
            file.save(save_path)
            print(f"✅ Fișier salvat temporar în: {save_path}")
            
            static_path = os.path.join('static', filename)
            os.replace(save_path, static_path)
            print(f"✅ Fișier mutat în static: {static_path}")
            
            # Verifică că fișierul există în static
            if os.path.exists(static_path):
                file_size = os.path.getsize(static_path)
                print(f"✅ Confirmat în static: {filename} ({file_size} bytes)")
            else:
                print(f"❌ EROARE: Fișierul nu există în static: {static_path}")
                raise Exception(f"Fișierul nu s-a salvat corect în static: {filename}")

            file_type = get_file_type(filename)
            
            # Extract detailed metadata based on file type
            file_metadata = {
                'filename': filename,
                'original_filename': file.filename,
                'type': file_type,
                'file_path': static_path,
                'upload_timestamp': datetime.now().isoformat(),
                'file_size_bytes': os.path.getsize(static_path),
                'mime_type': mimetypes.guess_type(filename)[0]
            }
            
            # Add type-specific metadata
            if file_type == 'image':
                image_meta = extract_image_metadata(static_path)
                file_metadata.update(image_meta)
            elif file_type == 'video':
                video_meta = extract_video_metadata(static_path)
                file_metadata.update(video_meta)
            
            files_data.append(file_metadata)
            
        except Exception as e:
            print(f"Upload error for {file.filename}: {e}")
            invalid_files.append(f"{file.filename} (upload failed)")

    # Save metadata for ML model consumption
    session_id = None
    if files_data:
        session_id = save_file_metadata(files_data)

    error_message = None
    if invalid_files:
        error_message = f"Fișiere invalide sau eșuate: {', '.join(invalid_files)}"

    success_message = None
    if files_data:
        success_message = f"S-au încărcat cu succes {len(files_data)} fișier(e). ID Sesiune: {session_id}"

    return render_template(
        "index.html",
        files_data=files_data,
        file_count=len(files_data),
        error=error_message,
        success_message=success_message,
        session_id=session_id
    )

@app.route('/api/metadata', methods=['GET'])
def get_metadata():
    """API endpoint to get all file metadata for ML model"""
    metadata = load_all_metadata()
    return jsonify(metadata)

@app.route('/api/metadata/<int:session_id>', methods=['GET'])
def get_session_metadata(session_id):
    """API endpoint to get metadata for a specific upload session"""
    metadata = load_all_metadata()
    for upload in metadata['uploads']:
        if upload['session_id'] == session_id:
            return jsonify(upload)
    return jsonify({'error': 'Sesiunea nu a fost găsită'}), 404

@app.route('/api/files/images', methods=['GET'])
def get_image_files():
    """API endpoint to get only image files metadata for ML model"""
    metadata = load_all_metadata()
    image_files = []
    for upload in metadata['uploads']:
        for file_data in upload['files']:
            if file_data['type'] == 'image':
                image_files.append(file_data)
    return jsonify({'images': image_files})

@app.route('/api/files/videos', methods=['GET'])
def get_video_files():
    """API endpoint to get only video files metadata for ML model"""
    metadata = load_all_metadata()
    video_files = []
    for upload in metadata['uploads']:
        for file_data in upload['files']:
            if file_data['type'] == 'video':
                video_files.append(file_data)
    return jsonify({'videos': video_files})

@app.route('/api/predict/<filename>', methods=['GET'])
def prepare_for_prediction(filename):
    """API endpoint to get file data formatted for ML model prediction"""
    metadata = load_all_metadata()
    
    # Find file in metadata
    for upload in metadata['uploads']:
        for file_data in upload['files']:
            if file_data['filename'] == filename:
                # Prepare data for ML model
                ml_data = {
                    'file_path': os.path.join('static', filename),
                    'filename': filename,
                    'type': file_data['type'],
                    'metadata': file_data,
                    'ready_for_prediction': True
                }
                
                # Add specific fields that ML models commonly need
                if file_data['type'] == 'image':
                    ml_data['input_shape'] = [file_data.get('height', 0), file_data.get('width', 0)]
                    ml_data['channels'] = 3 if file_data.get('mode') == 'RGB' else 1
                
                return jsonify(ml_data)
    
    return jsonify({'error': 'Fișierul nu a fost găsit'}), 404

@app.route('/api/yolo/detect/<filename>', methods=['GET'])
def yolo_detection(filename):
    """API endpoint for YOLO object detection"""
    try:
        print(f"🔍 YOLO Detection requested for: {filename}")
        
        # Verifică dacă fișierul există în static
        file_path = os.path.join('static', filename)
        uploads_path = os.path.join('uploads', filename)
        
        if not os.path.exists(file_path) and not os.path.exists(uploads_path):
            print(f"❌ File not found in both static and uploads: {filename}")
            return jsonify({
                'error': 'Fișier inexistent',
                'message': f'Fișierul {filename} nu a fost găsit',
                'details': f'Căutat în: {file_path} și {uploads_path}'
            }), 404
        
        # Verifică dacă este imagine validă
        valid_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'}
        file_extension = os.path.splitext(filename)[1].lower()
        if file_extension not in valid_extensions:
            print(f"❌ Invalid image format: {file_extension}")
            return jsonify({
                'error': 'Format invalid',
                'message': f'Fișierul {filename} nu este o imagine validă',
                'details': f'Extensie detectată: {file_extension}, extensii permise: {valid_extensions}'
            }), 400
        
        # Get confidence threshold
        try:
            confidence = float(request.args.get('confidence', 0.5))
            if confidence < 0.1 or confidence > 1.0:
                confidence = 0.5
            print(f"📊 Confidence threshold: {confidence}")
        except (ValueError, TypeError):
            confidence = 0.5
            print(f"⚠️ Invalid confidence parameter, using default: {confidence}")
        
        # Import și inițializare MediaPredictor
        print("🤖 Loading MediaPredictor...")
        try:
            from ml_model import MediaPredictor
            print("✅ MediaPredictor imported successfully")
        except ImportError as e:
            print(f"❌ MediaPredictor import failed: {e}")
            return jsonify({
                'error': 'Modelul YOLO nu este disponibil',
                'message': 'Eroare la importul MediaPredictor',
                'details': str(e)
            }), 503
        
        # Inițializează predictor
        try:
            predictor = MediaPredictor(base_url="http://localhost:5000")
            print("✅ MediaPredictor initialized successfully")
        except Exception as e:
            print(f"❌ MediaPredictor initialization failed: {e}")
            return jsonify({
                'error': 'Eroare la inițializarea predictorului',
                'message': str(e),
                'details': 'MediaPredictor nu s-a putut inițializa'
            }), 503
        
        # Run YOLO detection
        print("🎯 Running YOLO detection...")
        try:
            results = predictor.predict_yolo_objects(filename, confidence_threshold=confidence)
            
            if isinstance(results, dict) and 'error' in results:
                print(f"❌ YOLO detection returned error: {results}")
                return jsonify({
                    'error': 'Eroare în detecția YOLO',
                    'message': results.get('error', 'Eroare necunoscută'),
                    'details': results
                }), 500
            
            print(f"✅ YOLO detection completed successfully")
            print(f"📊 Results summary: {results.get('total_objects_detected', 0)} objects detected")
            
            return jsonify(results)
            
        except Exception as e:
            print(f"❌ YOLO detection failed with exception: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({
                'error': 'Detecția YOLO a eșuat',
                'message': str(e),
                'details': traceback.format_exc()
            }), 500
        
    except Exception as e:
        print(f"❌ Unexpected error in yolo_detection: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Eroare neașteptată',
            'message': str(e),
            'details': traceback.format_exc()
        }), 500

@app.route('/api/yolo/batch', methods=['GET'])
def yolo_batch_detection():
    """API endpoint for batch YOLO detection on all images"""
    try:
        from ml_model import MediaPredictor
        
        confidence = float(request.args.get('confidence', 0.5))
        predictor = MediaPredictor(base_url="http://localhost:5000")
        
        results = predictor.batch_predict_all_images(confidence_threshold=confidence)
        
        return jsonify(results)
        
    except ImportError:
        return jsonify({
            'error': 'Modelul YOLO nu este disponibil',
            'message': 'Instalează ultralytics: pip install ultralytics'
        }), 503
    except Exception as e:
        return jsonify({
            'error': 'Detecția în lot a eșuat',
            'message': str(e)
        }), 500

@app.route('/api/cleanup', methods=['POST'])
def cleanup_annotated_images():
    """Clean up old annotated images to save space"""
    try:
        import glob
        from datetime import datetime, timedelta
        
        # Remove annotated images older than 1 hour
        pattern = os.path.join('static', 'annotated_*')
        current_time = datetime.now()
        cleaned_count = 0
        
        for file_path in glob.glob(pattern):
            file_time = datetime.fromtimestamp(os.path.getctime(file_path))
            if current_time - file_time > timedelta(hours=1):
                try:
                    os.remove(file_path)
                    cleaned_count += 1
                except:
                    pass
        
        return jsonify({
            'message': f'S-au curățat {cleaned_count} imagini adnotate vechi',
            'cleaned_files': cleaned_count
        })
        
    except Exception as e:
        return jsonify({
            'error': 'Curățarea a eșuat',
            'message': str(e)
        }), 500

@app.route('/api/cleanup/all', methods=['POST'])
def cleanup_all_files():
    """Manual cleanup of all files (like startup cleanup but manual)"""
    try:
        print("🧹 Curățare manuală a tuturor fișierelor...")
        
        deleted_count = 0
        
        # Șterge fișierele din static (păstrează doar CSS)
        if os.path.exists('static'):
            for filename in os.listdir('static'):
                file_path = os.path.join('static', filename)
                if os.path.isfile(file_path) and not filename.endswith('.css'):
                    try:
                        os.remove(file_path)
                        print(f"   ✅ Șters: {filename}")
                        deleted_count += 1
                    except Exception as e:
                        print(f"   ❌ Nu s-a putut șterge {filename}: {e}")
        
        # Șterge fișierele din uploads
        if os.path.exists('uploads'):
            for filename in os.listdir('uploads'):
                file_path = os.path.join('uploads', filename)
                if os.path.isfile(file_path):
                    try:
                        os.remove(file_path)
                        print(f"   ✅ Șters: {filename}")
                        deleted_count += 1
                    except Exception as e:
                        print(f"   ❌ Nu s-a putut șterge {filename}: {e}")
        
        # Curăță metadata
        try:
            with open(METADATA_FILE, 'w', encoding='utf-8') as f:
                json.dump({'uploads': []}, f, indent=2)
            print(f"   ✅ Metadata curățată")
        except Exception as e:
            print(f"   ❌ Nu s-a putut curăța metadata: {e}")
        
        print("🎯 Curățare manuală completă!")
        
        return jsonify({
            'success': True,
            'message': f'S-au șters {deleted_count} fișiere prin curățare manuală',
            'deleted_count': deleted_count
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Curățarea manuală a eșuat: {str(e)}'
        }), 500

@app.route('/api/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    """Delete a specific file and its metadata"""
    try:
        # Check if file exists
        file_path = os.path.join('static', filename)
        if not os.path.exists(file_path):
            return jsonify({
                'success': False,
                'error': 'Fișierul nu a fost găsit'
            }), 404
        
        # Delete the file
        os.remove(file_path)
        
        # Delete any annotated versions
        import glob
        base_name = os.path.splitext(filename)[0]
        annotated_pattern = os.path.join('static', f'annotated_{base_name}*')
        for annotated_file in glob.glob(annotated_pattern):
            try:
                os.remove(annotated_file)
            except:
                pass
        
        # Remove from metadata
        metadata = load_all_metadata()
        for session in metadata['uploads']:
            session['files'] = [f for f in session['files'] if f['filename'] != filename]
        
        # Save updated metadata
        with open(METADATA_FILE, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return jsonify({
            'success': True,
            'message': f'Fișierul "{filename}" a fost șters cu succes'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Eroare la ștergerea fișierului: {str(e)}'
        }), 500

@app.route('/api/delete/all', methods=['DELETE'])
def delete_all_files():
    """Delete all uploaded files and metadata - funcționează de fiecare dată"""
    try:
        print("🗑️ Începe ștergerea tuturor fișierelor...")
        
        deleted_count = 0
        
        # Șterge toate fișierele din static (păstrează doar CSS)
        if os.path.exists('static'):
            print("📂 Verifică directorul static...")
            for filename in os.listdir('static'):
                file_path = os.path.join('static', filename)
                if os.path.isfile(file_path) and not filename.endswith('.css'):
                    try:
                        os.remove(file_path)
                        print(f"   ✅ Șters din static: {filename}")
                        deleted_count += 1
                    except Exception as e:
                        print(f"   ❌ Nu s-a putut șterge din static {filename}: {e}")
        
        # Șterge toate fișierele din uploads
        if os.path.exists('uploads'):
            print("📂 Verifică directorul uploads...")
            for filename in os.listdir('uploads'):
                file_path = os.path.join('uploads', filename)
                if os.path.isfile(file_path):
                    try:
                        os.remove(file_path)
                        print(f"   ✅ Șters din uploads: {filename}")
                        deleted_count += 1
                    except Exception as e:
                        print(f"   ❌ Nu s-a putut șterge din uploads {filename}: {e}")
        
        # Curăță metadata complet
        try:
            empty_metadata = {'uploads': []}
            with open(METADATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(empty_metadata, f, indent=2)
            print("   ✅ Metadata curățată complet")
        except Exception as e:
            print(f"   ❌ Nu s-a putut curăța metadata: {e}")
        
        print(f"🎯 Ștergere completă! Total șters: {deleted_count} fișiere")
        
        return jsonify({
            'success': True,
            'message': f'S-au șters {deleted_count} fișiere cu succes din toate directoarele',
            'deleted_count': deleted_count,
            'details': 'Toate fișierele au fost șterse din static și uploads'
        })
        
    except Exception as e:
        print(f"❌ Eroare la ștergerea tuturor fișierelor: {e}")
        return jsonify({
            'success': False,
            'error': f'Eroare la ștergerea fișierelor: {str(e)}'
        }), 500

if __name__ == "__main__":
    app.run(debug=True)
