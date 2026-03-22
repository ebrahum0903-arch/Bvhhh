from flask import Flask, render_template, request, send_file, jsonify
import os
import easyocr
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import re

app = Flask(__name__)

# تهيئة OCR
reader = easyocr.Reader(['ar', 'en'])

UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_image(image_path):
    """استخراج النصوص من الصورة"""
    # قراءة الصورة باستخدام OpenCV
    img = cv2.imread(image_path)
    
    # تحسين الصورة لتحسين القراءة
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
    
    # استخدام EasyOCR لقراءة النصوص
    results = reader.readtext(thresh, paragraph=False)
    
    extracted_data = {
        'name': '',
        'birth_date': '',
        'national_id': '',
        'place': ''
    }
    
    for (bbox, text, confidence) in results:
        if confidence > 0.3:
            # البحث عن الاسم (عادةً تحت "الإسم:" أو "الاسم:")
            if 'اسم' in text or 'الاسم' in text:
                # البحث عن الكلمة التالية التي تكون الاسم
                pass
            
            # البحث عن تاريخ الميلاد
            if 'ميلاد' in text or 'الميلاد' in text:
                # استخراج التاريخ (رقم)
                date_match = re.search(r'\d{4}[/-]\d{2}[/-]\d{2}', text)
                if date_match:
                    extracted_data['birth_date'] = date_match.group()
            
            # البحث عن أرقام (الرقم الوطني)
            numbers = re.findall(r'\d{8,}', text)
            if numbers and not extracted_data['national_id']:
                extracted_data['national_id'] = numbers[0]
    
    return extracted_data

def create_card(image_path, name, birth_date, output_path):
    """تصميم بطاقة جديدة بالبيانات المستخرجة"""
    img = Image.open(image_path)
    
    # تحويل لـ RGB إذا كانت RGBA
    if img.mode == 'RGBA':
        img = img.convert('RGB')
    
    draw = ImageDraw.Draw(img)
    
    # تحميل الخطوط
    font_name = ImageFont.truetype("1b.ttf", 36)
    font_date = ImageFont.truetype("2b.ttf", 31)
    
    # الإحداثيات (حسب القالب)
    name_x, name_y = 1053, 283
    birth_x, birth_y = 1053, 341
    
    text_color = (40, 40, 40)
    
    # كتابة البيانات
    draw.text((name_x, name_y), name, fill=text_color, font=font_name, anchor="ra")
    draw.text((birth_x, birth_y), birth_date, fill=text_color, font=font_date, anchor="ra")
    
    img.save(output_path)
    return output_path

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'لا يوجد ملف'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'لم يتم اختيار ملف'}), 400
    
    if file and allowed_file(file.filename):
        # حفظ الملف
        filename = f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # استخراج البيانات
        extracted_data = extract_text_from_image(filepath)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'extracted_data': extracted_data
        })
    
    return jsonify({'error': 'نوع الملف غير مدعوم'}), 400

@app.route('/design', methods=['POST'])
def design_card():
    data = request.json
    filename = data.get('filename')
    name = data.get('name')
    birth_date = data.get('birth_date')
    
    if not filename or not name or not birth_date:
        return jsonify({'error': 'بيانات ناقصة'}), 400
    
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    output_filename = f"output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
    
    try:
        create_card(filepath, name, birth_date, output_path)
        return jsonify({
            'success': True,
            'output_file': output_filename
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    return send_file(filepath, as_attachment=True)

if __name__ == '__main__':
    from datetime import datetime
    app.run(debug=True)