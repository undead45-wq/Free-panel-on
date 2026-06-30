#!/usr/bin/env python3
import os
import json
import hashlib
import base64
import datetime
import mimetypes
import socket
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import re
import shutil

PORT = 2087
USERNAME = "admin"
PASSWORD = "ZaruPanel2026"
UPLOAD_DIR = "/root/hosting_panel"
MAX_FILE_SIZE = 100 * 1024 * 1024
SESSION_TIMEOUT = 3600

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "files"), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "backup"), exist_ok=True)

sessions = {}

def get_public_ip():
    try:
        response = subprocess.check_output(['curl', '-s', 'ifconfig.me']).decode().strip()
        if response:
            return response
    except:
        pass
    try:
        response = subprocess.check_output(['curl', '-s', 'api.ipify.org']).decode().strip()
        if response:
            return response
    except:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

PUBLIC_IP = get_public_ip()

def get_mime_type(filename):
    ext = os.path.splitext(filename)[1].lower()
    mime_types = {
        '.html': 'text/html', '.htm': 'text/html', '.css': 'text/css',
        '.js': 'application/javascript', '.json': 'application/json',
        '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
        '.gif': 'image/gif', '.svg': 'image/svg+xml', '.ico': 'image/x-icon',
        '.txt': 'text/plain', '.pdf': 'application/pdf',
        '.zip': 'application/zip', '.rar': 'application/x-rar-compressed',
        '.gz': 'application/gzip', '.tar': 'application/x-tar',
        '.mp4': 'video/mp4', '.mp3': 'audio/mpeg', '.wav': 'audio/wav',
        '.py': 'text/x-python', '.sh': 'text/x-shellscript', '.php': 'text/x-php',
        '.xml': 'application/xml', '.csv': 'text/csv', '.md': 'text/markdown',
        '.yml': 'text/yaml', '.yaml': 'text/yaml', '.conf': 'text/plain',
        '.ini': 'text/plain', '.log': 'text/plain', '.webm': 'video/webm',
        '.exe': 'application/octet-stream', '.msi': 'application/octet-stream',
        '.dmg': 'application/octet-stream'
    }
    return mime_types.get(ext, 'application/octet-stream')

def auth_required(func):
    def wrapper(self, *args, **kwargs):
        if not self.check_session():
            self.send_response(302)
            self.send_header('Location', '/login')
            self.end_headers()
            return
        return func(self, *args, **kwargs)
    return wrapper

class HostingHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def check_session(self):
        cookie = self.headers.get('Cookie', '')
        session_id = None
        for c in cookie.split(';'):
            c = c.strip()
            if c.startswith('session='):
                session_id = c[8:]
                break
        if session_id and session_id in sessions:
            session = sessions[session_id]
            if (datetime.datetime.now() - session['created']).seconds < SESSION_TIMEOUT:
                session['created'] = datetime.datetime.now()
                return True
            else:
                del sessions[session_id]
        return False

    def create_session(self):
        session_id = base64.b64encode(os.urandom(24)).decode()
        sessions[session_id] = {
            'username': USERNAME,
            'created': datetime.datetime.now()
        }
        return session_id

    def send_html(self, content, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(content.encode())))
        self.end_headers()
        self.wfile.write(content.encode())

    def send_json(self, data, status=200):
        content = json.dumps(data)
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(content.encode())))
        self.end_headers()
        self.wfile.write(content.encode())

    def send_file(self, filepath):
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            mime = get_mime_type(filepath)
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(404, str(e))

    def send_download(self, filepath):
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Content-Disposition', f'attachment; filename="{os.path.basename(filepath)}"')
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(404, str(e))

    def parse_form(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode()
        return urllib.parse.parse_qs(body)

    def parse_multipart(self):
        content_type = self.headers.get('Content-Type', '')
        boundary = content_type.split('boundary=')[-1]
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        parts = body.split(('--' + boundary).encode())
        result = {}
        files = []
        for part in parts:
            if not part.strip():
                continue
            headers, content = part.split(b'\r\n\r\n', 1)
            headers = headers.decode()
            if 'Content-Disposition' in headers:
                name_match = re.search(r'name="([^"]+)"', headers)
                filename_match = re.search(r'filename="([^"]+)"', headers)
                if filename_match:
                    filename = filename_match.group(1)
                    if filename:
                        content = content.rstrip(b'\r\n')
                        files.append({
                            'filename': filename,
                            'content': content
                        })
                elif name_match:
                    name = name_match.group(1)
                    result[name] = content.decode().strip()
        result['files'] = files
        return result

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        
        if path == '/login':
            self.route_login()
        elif path == '/logout':
            self.route_logout()
        elif path == '/':
            self.route_index()
        elif path.startswith('/view/'):
            filename = path[6:]
            filepath = os.path.join(UPLOAD_DIR, "files", filename)
            if os.path.exists(filepath) and os.path.isfile(filepath):
                self.send_file(filepath)
            else:
                self.send_error(404, 'File not found')
        elif path.startswith('/download/'):
            filename = path[10:]
            filepath = os.path.join(UPLOAD_DIR, "files", filename)
            if os.path.exists(filepath) and os.path.isfile(filepath):
                self.send_download(filepath)
            else:
                self.send_error(404, 'File not found')
        elif path.startswith('/delete/'):
            filename = path[8:]
            self.route_delete(filename)
        elif path.startswith('/icon/'):
            icon_type = path[6:]
            self.send_icon(icon_type)
        else:
            self.send_error(404, 'Not found')

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        
        if path == '/login':
            self.route_login_post()
        elif path == '/upload':
            self.route_upload()
        else:
            self.send_error(404, 'Not found')

    def route_login(self):
        self.send_html(LOGIN_PAGE)

    def route_login_post(self):
        data = self.parse_form()
        username = data.get('username', [''])[0]
        password = data.get('password', [''])[0]
        if username == USERNAME and password == PASSWORD:
            session_id = self.create_session()
            self.send_response(302)
            self.send_header('Location', '/')
            self.send_header('Set-Cookie', f'session={session_id}; path=/')
            self.end_headers()
        else:
            self.send_html(LOGIN_PAGE.replace('<!-- ERROR -->', '<div style="background:#f8d7da;color:#721c24;padding:12px;border-radius:8px;margin:10px 0;">Invalid credentials!</div>'))

    def route_logout(self):
        cookie = self.headers.get('Cookie', '')
        for c in cookie.split(';'):
            c = c.strip()
            if c.startswith('session='):
                session_id = c[8:]
                if session_id in sessions:
                    del sessions[session_id]
                break
        self.send_response(302)
        self.send_header('Location', '/login')
        self.send_header('Set-Cookie', 'session=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT')
        self.end_headers()

    @auth_required
    def route_index(self):
        files = []
        upload_dir = os.path.join(UPLOAD_DIR, "files")
        for f in os.listdir(upload_dir):
            filepath = os.path.join(upload_dir, f)
            if os.path.isfile(filepath):
                stat = os.stat(filepath)
                files.append({
                    'name': f,
                    'size': stat.st_size,
                    'modified': datetime.datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
                    'type': get_mime_type(f)
                })
        files.sort(key=lambda x: x['modified'], reverse=True)
        
        html = DASHBOARD_PAGE
        file_rows = ''
        for f in files:
            size = f['size']
            if size < 1024:
                size_str = f'{size} B'
            elif size < 1024 * 1024:
                size_str = f'{size/1024:.1f} KB'
            else:
                size_str = f'{size/(1024*1024):.1f} MB'
            
            icon = '📄'
            if f['type'].startswith('image/'):
                icon = '🖼️'
            elif f['type'].startswith('video/'):
                icon = '🎬'
            elif f['type'].startswith('audio/'):
                icon = '🎵'
            elif f['name'].endswith(('.zip', '.rar', '.gz', '.tar')):
                icon = '📦'
            elif f['name'].endswith(('.py', '.js', '.html', '.css')):
                icon = '💻'
            elif f['name'].endswith(('.pdf')):
                icon = '📕'
            
            file_rows += f'''
            <tr>
                <td style="padding:12px;"><span style="font-size:24px;">{icon}</span></td>
                <td style="padding:12px;"><a href="/view/{f['name']}" target="_blank">{f['name']}</a></td>
                <td style="padding:12px;">{size_str}</td>
                <td style="padding:12px;">{f['modified']}</td>
                <td style="padding:12px;">
                    <a href="/view/{f['name']}" target="_blank" style="color:#667eea;text-decoration:none;margin-right:10px;">View</a>
                    <a href="/download/{f['name']}" style="color:#667eea;text-decoration:none;margin-right:10px;">Download</a>
                    <a href="/delete/{f['name']}" onclick="return confirm('Delete this file?')" style="color:#dc3545;text-decoration:none;">Delete</a>
                </td>
            </tr>
            '''
        
        html = html.replace('<!-- FILES -->', file_rows)
        
        upload_dir_size = 0
        for root, dirs, files_list in os.walk(os.path.join(UPLOAD_DIR, "files")):
            for f in files_list:
                upload_dir_size += os.path.getsize(os.path.join(root, f))
        
        if upload_dir_size < 1024:
            size_str = f'{upload_dir_size} B'
        elif upload_dir_size < 1024 * 1024:
            size_str = f'{upload_dir_size/1024:.1f} KB'
        else:
            size_str = f'{upload_dir_size/(1024*1024):.1f} MB'
        
        html = html.replace('<!-- STORAGE -->', f'Used: {size_str}')
        html = html.replace('<!-- FILE_COUNT -->', str(len(files)))
        html = html.replace('<!-- PUBLIC_IP -->', PUBLIC_IP)
        html = html.replace('<!-- PORT -->', str(PORT))
        self.send_html(html)

    @auth_required
    def route_upload(self):
        try:
            data = self.parse_multipart()
            uploaded = 0
            errors = 0
            
            for file_data in data.get('files', []):
                filename = file_data['filename']
                content = file_data['content']
                
                if len(content) > MAX_FILE_SIZE:
                    errors += 1
                    continue
                
                filepath = os.path.join(UPLOAD_DIR, "files", filename)
                with open(filepath, 'wb') as f:
                    f.write(content)
                uploaded += 1
            
            self.send_json({'success': True, 'uploaded': uploaded, 'errors': errors})
        except Exception as e:
            self.send_json({'success': False, 'error': str(e)}, 500)

    @auth_required
    def route_delete(self, filename):
        filepath = os.path.join(UPLOAD_DIR, "files", filename)
        if os.path.exists(filepath) and os.path.isfile(filepath):
            os.remove(filepath)
            self.send_response(302)
            self.send_header('Location', '/')
            self.end_headers()
        else:
            self.send_error(404, 'File not found')

    def send_icon(self, icon_type):
        svg_icons = {
            'file': '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
            'image': '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>',
            'video': '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>',
            'audio': '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>',
            'archive': '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="21 8 21 21 3 21 3 8"/><rect x="1" y="3" width="22" height="5"/><line x1="10" y1="12" x2="14" y2="12"/></svg>',
            'code': '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
            'pdf': '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="16" x2="16" y2="16"/><line x1="8" y1="12" x2="12" y2="12"/></svg>',
            'upload': '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>'
        }
        svg = svg_icons.get(icon_type, svg_icons['file'])
        self.send_response(200)
        self.send_header('Content-Type', 'image/svg+xml')
        self.send_header('Content-Length', str(len(svg)))
        self.end_headers()
        self.wfile.write(svg.encode())

LOGIN_PAGE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Zaru Hosting Panel</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
        }
        .login-container {
            background: white;
            padding: 40px;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            width: 100%;
            max-width: 400px;
        }
        .login-title {
            text-align: center;
            margin-bottom: 30px;
            font-size: 28px;
            font-weight: 700;
            color: #2d3748;
        }
        .login-title span { color: #667eea; }
        .form-group { margin-bottom: 20px; }
        .form-group label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #4a5568;
        }
        .form-group input {
            width: 100%;
            padding: 12px 16px;
            border: 2px solid #e2e8f0;
            border-radius: 8px;
            font-size: 16px;
            transition: border-color 0.3s;
        }
        .form-group input:focus {
            outline: none;
            border-color: #667eea;
        }
        .login-btn {
            width: 100%;
            padding: 14px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 18px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s;
        }
        .login-btn:hover { transform: scale(1.02); }
        .error { display: none; }
        <!-- ERROR -->
    </style>
</head>
<body>
    <div class="login-container">
        <div class="login-title"><span>Zaru</span> Panel</div>
        <div id="error" class="error"></div>
        <form method="POST">
            <div class="form-group">
                <label>Username</label>
                <input type="text" name="username" required>
            </div>
            <div class="form-group">
                <label>Password</label>
                <input type="password" name="password" required>
            </div>
            <button type="submit" class="login-btn">Login</button>
        </form>
    </div>
</body>
</html>
'''

DASHBOARD_PAGE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Zaru Hosting Panel</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #f7fafc;
            min-height: 100vh;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px 40px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }
        .header h1 { font-size: 24px; font-weight: 700; }
        .header h1 span { font-weight: 300; }
        .header-info {
            display: flex;
            align-items: center;
            gap: 20px;
            font-size: 14px;
        }
        .header-info a {
            color: white;
            text-decoration: none;
            padding: 8px 16px;
            background: rgba(255,255,255,0.2);
            border-radius: 6px;
            transition: background 0.3s;
        }
        .header-info a:hover { background: rgba(255,255,255,0.3); }
        .container { max-width: 1400px; margin: 30px auto; padding: 0 20px; }
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }
        .stat-card .label { color: #718096; font-size: 14px; }
        .stat-card .value { font-size: 28px; font-weight: 700; color: #2d3748; margin-top: 5px; }
        .upload-section {
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            margin-bottom: 30px;
        }
        .upload-section h2 { margin-bottom: 15px; color: #2d3748; }
        .upload-area {
            border: 2px dashed #e2e8f0;
            border-radius: 8px;
            padding: 40px;
            text-align: center;
            transition: border-color 0.3s;
            cursor: pointer;
        }
        .upload-area:hover { border-color: #667eea; }
        .upload-area input[type="file"] { display: none; }
        .upload-area label {
            cursor: pointer;
            color: #4a5568;
            font-size: 16px;
        }
        .upload-area .upload-icon { font-size: 48px; display: block; margin-bottom: 10px; }
        .file-list {
            background: white;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            overflow: hidden;
        }
        .file-list table {
            width: 100%;
            border-collapse: collapse;
        }
        .file-list th {
            background: #f7fafc;
            padding: 15px 12px;
            text-align: left;
            font-weight: 600;
            color: #4a5568;
            border-bottom: 2px solid #e2e8f0;
        }
        .file-list td {
            padding: 12px;
            border-bottom: 1px solid #e2e8f0;
            color: #2d3748;
        }
        .file-list tr:hover { background: #f7fafc; }
        .file-list a { color: #667eea; text-decoration: none; }
        .file-list a:hover { text-decoration: underline; }
        .empty-state {
            text-align: center;
            padding: 60px 20px;
            color: #a0aec0;
        }
        .empty-state .empty-icon { font-size: 64px; display: block; margin-bottom: 15px; }
        .progress-bar {
            width: 100%;
            height: 4px;
            background: #e2e8f0;
            border-radius: 2px;
            margin-top: 10px;
            display: none;
        }
        .progress-bar .progress {
            height: 100%;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 2px;
            width: 0%;
            transition: width 0.3s;
        }
        @media (max-width: 768px) {
            .header { flex-direction: column; gap: 10px; text-align: center; }
            .header-info { flex-wrap: wrap; justify-content: center; }
            .stats { grid-template-columns: 1fr 1fr; }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1><span>Zaru</span> Hosting Panel</h1>
        <div class="header-info">
            <span>IP: <!-- PUBLIC_IP -->:<!-- PORT --></span>
            <a href="/logout">Logout</a>
        </div>
    </div>
    <div class="container">
        <div class="stats">
            <div class="stat-card">
                <div class="label">Total Files</div>
                <div class="value"><!-- FILE_COUNT --></div>
            </div>
            <div class="stat-card">
                <div class="label">Storage Used</div>
                <div class="value"><!-- STORAGE --></div>
            </div>
        </div>
        <div class="upload-section">
            <h2>Upload Files</h2>
            <div class="upload-area" id="dropZone">
                <span class="upload-icon">📤</span>
                <label for="fileInput">Drag & drop files here or click to browse</label>
                <input type="file" id="fileInput" multiple>
                <div class="progress-bar" id="progressBar">
                    <div class="progress" id="progress"></div>
                </div>
                <div id="uploadStatus" style="margin-top:10px;color:#4a5568;"></div>
            </div>
        </div>
        <div class="file-list">
            <table>
                <thead>
                    <tr>
                        <th>Type</th>
                        <th>File Name</th>
                        <th>Size</th>
                        <th>Modified</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody id="fileList">
                    <!-- FILES -->
                </tbody>
            </table>
        </div>
    </div>
    <script>
        const fileInput = document.getElementById('fileInput');
        const dropZone = document.getElementById('dropZone');
        const progressBar = document.getElementById('progressBar');
        const progress = document.getElementById('progress');
        const uploadStatus = document.getElementById('uploadStatus');

        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.style.borderColor = '#667eea';
        });

        dropZone.addEventListener('dragleave', () => {
            dropZone.style.borderColor = '#e2e8f0';
        });

        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.style.borderColor = '#e2e8f0';
            if (e.dataTransfer.files.length > 0) {
                fileInput.files = e.dataTransfer.files;
                uploadFiles();
            }
        });

        fileInput.addEventListener('change', uploadFiles);

        async function uploadFiles() {
            const files = fileInput.files;
            if (files.length === 0) return;

            progressBar.style.display = 'block';
            uploadStatus.textContent = `Uploading ${files.length} files...`;

            const formData = new FormData();
            for (let file of files) {
                formData.append('files', file);
            }

            try {
                const xhr = new XMLHttpRequest();
                xhr.upload.addEventListener('progress', (e) => {
                    if (e.lengthComputable) {
                        const percent = (e.loaded / e.total) * 100;
                        progress.style.width = percent + '%';
                    }
                });

                xhr.onload = () => {
                    if (xhr.status === 200) {
                        const response = JSON.parse(xhr.responseText);
                        if (response.success) {
                            uploadStatus.textContent = `Uploaded ${response.uploaded} files successfully!`;
                            setTimeout(() => location.reload(), 1000);
                        } else {
                            uploadStatus.textContent = 'Upload failed: ' + (response.error || 'Unknown error');
                            progressBar.style.display = 'none';
                        }
                    } else {
                        uploadStatus.textContent = 'Upload failed with status: ' + xhr.status;
                        progressBar.style.display = 'none';
                    }
                };

                xhr.onerror = () => {
                    uploadStatus.textContent = 'Network error during upload';
                    progressBar.style.display = 'none';
                };

                xhr.open('POST', '/upload');
                xhr.send(formData);
            } catch (error) {
                uploadStatus.textContent = 'Error: ' + error.message;
                progressBar.style.display = 'none';
            }
        }
    </script>
</body>
</html>
'''

if __name__ == '__main__':
    print('=' * 60)
    print('Zaru Hosting Panel')
    print('=' * 60)
    print(f'IP: {PUBLIC_IP}')
    print(f'Port: {PORT}')
    print(f'URL: http://{PUBLIC_IP}:{PORT}')
    print(f'Username: {USERNAME}')
    print(f'Password: {PASSWORD}')
    print('=' * 60)
    print('Files stored in: ' + os.path.join(UPLOAD_DIR, "files"))
    print('=' * 60)
    
    server = HTTPServer(('0.0.0.0', PORT), HostingHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nShutting down...')
        server.shutdown()