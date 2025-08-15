#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Servidor OTA para ESP32 - Versión HTTPS
Autor: Omar Basaldua Gonzalez - 2022371134
Current Date: 2025-08-15 07:32:01 UTC
Current User: Omar12e44
"""

import os
import json
import hashlib
import ssl
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_file, redirect, url_for, flash
from werkzeug.utils import secure_filename
import logging

# Configuración del servidor
app = Flask(__name__)
app.secret_key = 'esp32_ota_secret_key_2022371134_omar12e44'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Configuración de directorios
UPLOAD_FOLDER = 'ota_files'
CERT_FOLDER = 'certs'
ALLOWED_EXTENSIONS = {'bin'}

# Crear directorios si no existen
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(CERT_FOLDER, exist_ok=True)

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_self_signed_cert():
    """Generar certificados autofirmados para HTTPS"""
    cert_file = os.path.join(CERT_FOLDER, 'server.crt')
    key_file = os.path.join(CERT_FOLDER, 'server.key')
    
    if not os.path.exists(cert_file) or not os.path.exists(key_file):
        logger.info("🔐 Generando certificados SSL autofirmados...")
        
        # Comando para generar certificados autofirmados
        import subprocess
        
        try:
            # Generar clave privada
            subprocess.run([
                'openssl', 'genrsa', '-out', key_file, '2048'
            ], check=True, capture_output=True)
            
            # Generar certificado autofirmado
            subprocess.run([
                'openssl', 'req', '-new', '-x509', '-key', key_file,
                '-out', cert_file, '-days', '365', '-subj',
                '/C=MX/ST=Estado/L=Ciudad/O=Omar12e44/CN=192.168.100.5'
            ], check=True, capture_output=True)
            
            logger.info("✅ Certificados SSL generados correctamente")
            
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Error generando certificados: {e}")
            logger.info("💡 Instala OpenSSL: sudo apt install openssl (Linux) o brew install openssl (Mac)")
            return None, None
        except FileNotFoundError:
            logger.error("❌ OpenSSL no encontrado en el sistema")
            logger.info("💡 Instala OpenSSL: sudo apt install openssl (Linux) o brew install openssl (Mac)")
            return None, None
    
    return cert_file, key_file

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def calculate_sha256(file_path):
    """Calcula el SHA256 de un archivo"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()

def get_firmware_info():
    """Obtiene información del firmware actual"""
    firmware_file = os.path.join(UPLOAD_FOLDER, 'current_firmware.bin')
    metadata_file = os.path.join(UPLOAD_FOLDER, 'firmware_metadata.json')
    
    if not os.path.exists(firmware_file) or not os.path.exists(metadata_file):
        return None
    
    try:
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        # Verificar que el archivo aún existe y calcular SHA256 actual
        if os.path.exists(firmware_file):
            current_sha256 = calculate_sha256(firmware_file)
            metadata['sha256'] = current_sha256
            metadata['file_size'] = os.path.getsize(firmware_file)
        
        return metadata
    except:
        return None

@app.route('/')
def dashboard():
    """Dashboard principal"""
    firmware_info = get_firmware_info()
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
    
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>🔒 ESP32 HTTPS OTA Server - Omar12e44</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
            .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
            .header {{ text-align: center; margin-bottom: 30px; }}
            .status {{ padding: 15px; border-radius: 5px; margin: 20px 0; }}
            .success {{ background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }}
            .warning {{ background: #fff3cd; color: #856404; border: 1px solid #ffeaa7; }}
            .info {{ background: #d1ecf1; color: #0c5460; border: 1px solid #bee5eb; }}
            .https {{ background: #d1ecf1; color: #0c5460; border: 2px solid #28a745; }}
            .upload-form {{ background: #f8f9fa; padding: 20px; border-radius: 5px; margin: 20px 0; }}
            .btn {{ padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; }}
            .btn:hover {{ background: #0056b3; }}
            .form-group {{ margin: 15px 0; }}
            label {{ display: block; margin-bottom: 5px; font-weight: bold; }}
            input[type="file"], input[type="text"] {{ width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }}
            .endpoints {{ background: #e9ecef; padding: 15px; border-radius: 5px; margin: 20px 0; }}
            .endpoint {{ margin: 5px 0; font-family: monospace; }}
            .ssl-info {{ background: #28a745; color: white; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🔒 ESP32 HTTPS OTA Server</h1>
                <p><strong>Omar Basaldua Gonzalez - 2022371134 (Omar12e44)</strong></p>
                <p><strong>Server Time: {current_time}</strong></p>
            </div>
            
            <div class="ssl-info">
                <h3>🔐 HTTPS SSL/TLS Enabled</h3>
                <p>✅ Secure connection established</p>
                <p>🔑 Self-signed certificate active</p>
                <p>👤 Current user: Omar12e44</p>
            </div>
    """
    
    if firmware_info:
        html_template += f"""
            <div class="status success">
                <h3>✅ Firmware Actual Disponible</h3>
                <p><strong>Versión:</strong> {firmware_info.get('version', 'N/A')}</p>
                <p><strong>SHA256:</strong> {firmware_info.get('sha256', 'N/A')[:16]}...</p>
                <p><strong>Tamaño:</strong> {firmware_info.get('file_size', 0):,} bytes</p>
                <p><strong>Fecha:</strong> {firmware_info.get('upload_date', 'N/A')}</p>
                <p><strong>Subido por:</strong> Omar12e44</p>
            </div>
        """
    else:
        html_template += """
            <div class="status warning">
                <h3>⚠️ No hay firmware disponible</h3>
                <p>Sube un archivo .bin para empezar</p>
            </div>
        """
    
    html_template += """
            <div class="upload-form">
                <h3>📤 Subir Nuevo Firmware</h3>
                <form action="/upload" method="post" enctype="multipart/form-data">
                    <div class="form-group">
                        <label for="version">Versión:</label>
                        <input type="text" id="version" name="version" value="1.0.3" required>
                    </div>
                    <div class="form-group">
                        <label for="file">Archivo .bin:</label>
                        <input type="file" id="file" name="file" accept=".bin" required>
                    </div>
                    <button type="submit" class="btn">Subir Firmware (Omar12e44)</button>
                </form>
            </div>
            
            <div class="endpoints">
                <h3>🔗 HTTPS Endpoints ESP32</h3>
                <div class="endpoint">GET https://192.168.100.5:8443/ota/version - Verificar versión</div>
                <div class="endpoint">GET https://192.168.100.5:8443/ota/update - Descargar firmware</div>
                <div class="endpoint">POST https://192.168.100.5:8443/api/firmware/upload - Subir firmware</div>
                <div class="endpoint">GET https://192.168.100.5:8443/api/test - Test conectividad</div>
            </div>
            
            <div class="info">
                <h3>📋 Instrucciones HTTPS</h3>
                <ol>
                    <li>🔐 El servidor ahora usa HTTPS con certificado autofirmado</li>
                    <li>📱 Configura ESP32 para aceptar certificados autofirmados</li>
                    <li>📤 Sube firmware usando el formulario arriba</li>
                    <li>🚀 El ESP32 descargará via HTTPS seguro</li>
                </ol>
                
                <h4>🔧 Configuración ESP32:</h4>
                <p><code>skip_cert_common_name_check = true</code></p>
                <p><code>use_global_ca_store = false</code></p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_template

@app.route('/api/firmware/current')
@app.route('/ota/version')
def get_current_version():
    """API para obtener versión actual del firmware"""
    logger.info(f"🔐 HTTPS: ESP32 consultando versión de firmware - User: Omar12e44")
    firmware_info = get_firmware_info()
    
    if firmware_info:
        response = {
            'version': firmware_info.get('version', '1.0.0'),
            'sha256': firmware_info.get('sha256', ''),
            'upload_date': firmware_info.get('upload_date', ''),
            'file_size': firmware_info.get('file_size', 0),
            'server_type': 'HTTPS',
            'uploaded_by': 'Omar12e44',
            'server_time': datetime.now().isoformat()
        }
        logger.info(f"✅ HTTPS: Respondiendo con versión: {response['version']} para Omar12e44")
        return jsonify(response)
    else:
        logger.warning("⚠️ HTTPS: No hay firmware disponible")
        return jsonify({
            'version': '0.0.0',
            'sha256': '',
            'upload_date': '',
            'file_size': 0,
            'server_type': 'HTTPS',
            'error': 'No firmware available'
        }), 404

@app.route('/ota/update')
def download_firmware():
    """Endpoint para descargar firmware - usado por ESP32"""
    firmware_file = os.path.join(UPLOAD_FOLDER, 'current_firmware.bin')
    
    if os.path.exists(firmware_file):
        file_size = os.path.getsize(firmware_file)
        logger.info(f"🔐 HTTPS: ESP32 descargando firmware: {firmware_file} ({file_size:,} bytes) - User: Omar12e44")
        
        response = send_file(firmware_file, 
                           as_attachment=True, 
                           download_name='firmware.bin',
                           mimetype='application/octet-stream')
        
        # Headers para mejor compatibilidad con ESP32
        response.headers['Content-Length'] = str(file_size)
        response.headers['Connection'] = 'close'
        response.headers['X-Uploaded-By'] = 'Omar12e44'
        response.headers['X-Server-Type'] = 'HTTPS'
        
        return response
    else:
        logger.warning("❌ HTTPS: ESP32 solicitó firmware pero no hay archivo disponible")
        return jsonify({'error': 'No firmware available', 'server_type': 'HTTPS'}), 404

@app.route('/api/firmware/upload', methods=['POST'])
def upload_firmware():
    """API para subir nuevo firmware"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    version = request.form.get('version', '1.0.0')
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        # Guardar archivo temporal
        filename = secure_filename(file.filename)
        temp_path = os.path.join(UPLOAD_FOLDER, f'temp_{filename}')
        file.save(temp_path)
        
        # Calcular SHA256
        sha256 = calculate_sha256(temp_path)
        file_size = os.path.getsize(temp_path)
        
        # Renombrar a archivo actual
        current_firmware_path = os.path.join(UPLOAD_FOLDER, 'current_firmware.bin')
        if os.path.exists(current_firmware_path):
            # Hacer backup del firmware anterior
            backup_path = os.path.join(UPLOAD_FOLDER, f'backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.bin')
            os.rename(current_firmware_path, backup_path)
        
        os.rename(temp_path, current_firmware_path)
        
        # Guardar metadata
        metadata = {
            'version': version,
            'sha256': sha256,
            'upload_date': datetime.now().isoformat(),
            'file_size': file_size,
            'original_filename': filename,
            'uploaded_by': 'Omar12e44',
            'server_type': 'HTTPS',
            'upload_time_utc': '2025-08-15 07:32:01'
        }
        
        metadata_file = os.path.join(UPLOAD_FOLDER, 'firmware_metadata.json')
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"✅ HTTPS: Firmware subido por Omar12e44: versión {version}, SHA256: {sha256[:16]}..., tamaño: {file_size:,} bytes")
        
        return jsonify({
            'message': 'Firmware uploaded successfully via HTTPS',
            'version': version,
            'sha256': sha256,
            'file_size': file_size,
            'uploaded_by': 'Omar12e44',
            'server_type': 'HTTPS',
            'upload_time': datetime.now().isoformat()
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/upload', methods=['GET', 'POST'])
def upload_page():
    """Página web para subir firmware"""
    if request.method == 'POST':
        if 'file' not in request.files:
            return redirect(url_for('dashboard'))
        
        file = request.files['file']
        version = request.form.get('version', '1.0.0')
        
        if file.filename == '':
            return redirect(url_for('dashboard'))
        
        if file and allowed_file(file.filename):
            try:
                # Usar la misma lógica que la API
                filename = secure_filename(file.filename)
                temp_path = os.path.join(UPLOAD_FOLDER, f'temp_{filename}')
                file.save(temp_path)
                
                sha256 = calculate_sha256(temp_path)
                file_size = os.path.getsize(temp_path)
                
                current_firmware_path = os.path.join(UPLOAD_FOLDER, 'current_firmware.bin')
                if os.path.exists(current_firmware_path):
                    backup_path = os.path.join(UPLOAD_FOLDER, f'backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.bin')
                    os.rename(current_firmware_path, backup_path)
                
                os.rename(temp_path, current_firmware_path)
                
                metadata = {
                    'version': version,
                    'sha256': sha256,
                    'upload_date': datetime.now().isoformat(),
                    'file_size': file_size,
                    'original_filename': filename,
                    'uploaded_by': 'Omar12e44',
                    'server_type': 'HTTPS'
                }
                
                metadata_file = os.path.join(UPLOAD_FOLDER, 'firmware_metadata.json')
                with open(metadata_file, 'w') as f:
                    json.dump(metadata, f, indent=2)
                
                logger.info(f"✅ HTTPS Web: Firmware subido por Omar12e44 via web interface")
                return redirect(url_for('dashboard'))
                
            except Exception as e:
                logger.error(f"❌ Error subiendo firmware: {str(e)}")
                return redirect(url_for('dashboard'))
        else:
            return redirect(url_for('dashboard'))
    
    return redirect(url_for('dashboard'))

@app.route('/api/test')
def test_connectivity():
    """Endpoint para probar conectividad"""
    return jsonify({
        'status': 'ok',
        'server': 'ESP32 HTTPS OTA Server',
        'timestamp': datetime.now().isoformat(),
        'author': 'Omar Basaldua Gonzalez - 2022371134',
        'user': 'Omar12e44',
        'server_type': 'HTTPS',
        'ssl_enabled': True,
        'current_time_utc': '2025-08-15 07:32:01'
    })

@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File too large. Maximum size is 16MB.', 'server_type': 'HTTPS'}), 413

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Endpoint not found', 'server_type': 'HTTPS'}), 404

if __name__ == '__main__':
    # Generar certificados SSL
    cert_file, key_file = generate_self_signed_cert()
    
    if cert_file and key_file:
        # Configurar contexto SSL
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert_file, key_file)
        
        port = 8443  # Puerto HTTPS estándar alternativo
        
        print("🔐 Servidor HTTPS OTA ESP32 iniciando...")
        print(f"👤 Usuario: Omar12e44")
        print(f"📅 Fecha: 2025-08-15 07:32:01 UTC")
        print(f"🌐 Dashboard: https://192.168.100.5:{port}")
        print(f"🔗 API Version: https://192.168.100.5:{port}/ota/version")
        print(f"📤 API Upload: https://192.168.100.5:{port}/api/firmware/upload")
        print(f"⬇️  OTA Download: https://192.168.100.5:{port}/ota/update")
        print(f"🔍 Test: https://192.168.100.5:{port}/api/test")
        print("")
        print("🔐 SSL/TLS Configuration:")
        print(f"   📜 Certificate: {cert_file}")
        print(f"   🔑 Private Key: {key_file}")
        print("   ⚠️  Self-signed certificate (accept in browser)")
        print("")
        print("🔧 Comandos ESP32 via MQTT:")
        print("   - 'ota_now' : Iniciar actualización HTTPS OTA")
        print("   - 'check_now' : Verificar versión disponible")
        print("   - 'ota_force' : Forzar actualización")
        print("")
        
        try:
            app.run(host='0.0.0.0', port=port, debug=True, ssl_context=context)
        except Exception as e:
            logger.error(f"❌ Error starting HTTPS server: {e}")
            print("💡 Fallback: Ejecutando en modo HTTP...")
            app.run(host='0.0.0.0', port=8080, debug=True)
    else:
        print("❌ No se pudieron generar certificados SSL")
        print("💡 Ejecutando en modo HTTP fallback...")
        app.run(host='0.0.0.0', port=8080, debug=True)