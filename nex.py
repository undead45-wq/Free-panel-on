import os
import socket
import requests
from flask import Flask, render_template_string, jsonify

app = Flask(__name__)
PORT = 8390

HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>NEXUS</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            background: #0a0a12;
            font-family: 'Inter', -apple-system, sans-serif;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
            -webkit-font-smoothing: antialiased;
            overflow: hidden;
        }
        
        .bg-glow {
            position: fixed;
            width: 600px;
            height: 600px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(102, 126, 234, 0.06), transparent 70%);
            top: -200px;
            right: -200px;
            z-index: 0;
            animation: glowFloat 8s ease-in-out infinite;
        }
        
        .bg-glow-2 {
            position: fixed;
            width: 400px;
            height: 400px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(118, 75, 162, 0.04), transparent 70%);
            bottom: -100px;
            left: -100px;
            z-index: 0;
            animation: glowFloat 10s ease-in-out infinite reverse;
        }
        
        @keyframes glowFloat {
            0%, 100% { transform: translate(0, 0) scale(1); }
            50% { transform: translate(30px, -30px) scale(1.1); }
        }
        
        .container {
            position: relative;
            z-index: 1;
            max-width: 520px;
            width: 100%;
            background: linear-gradient(165deg, rgba(13, 13, 26, 0.95), rgba(6, 6, 14, 0.98));
            border-radius: 40px;
            padding: 48px 36px 40px;
            border: 1px solid rgba(102, 126, 234, 0.08);
            box-shadow: 0 32px 64px -16px rgba(0,0,0,0.8), inset 0 1px 0 rgba(255,255,255,0.02);
            backdrop-filter: blur(20px);
            text-align: center;
            transition: all 0.3s ease;
        }
        
        .container:hover {
            border-color: rgba(102, 126, 234, 0.15);
            box-shadow: 0 40px 80px -20px rgba(102, 126, 234, 0.05), inset 0 1px 0 rgba(255,255,255,0.02);
        }
        
        .icon-wrapper {
            width: 72px;
            height: 72px;
            margin: 0 auto 24px;
            background: linear-gradient(135deg, rgba(102, 126, 234, 0.15), rgba(118, 75, 162, 0.10));
            border-radius: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
            border: 1px solid rgba(102, 126, 234, 0.08);
            animation: pulseIcon 2s ease-in-out infinite;
        }
        
        @keyframes pulseIcon {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.05); }
        }
        
        .icon-wrapper i {
            font-size: 32px;
            color: #667eea;
        }
        
        .badge {
            display: inline-block;
            background: rgba(74, 222, 128, 0.08);
            border: 1px solid rgba(74, 222, 128, 0.10);
            padding: 4px 16px;
            border-radius: 20px;
            font-size: 11px;
            color: #4ade80;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 16px;
        }
        
        .badge i {
            margin-right: 6px;
            font-size: 10px;
        }
        
        .title {
            font-size: 28px;
            font-weight: 800;
            color: #fff;
            letter-spacing: -0.5px;
            margin-bottom: 8px;
        }
        
        .title span {
            background: linear-gradient(135deg, #667eea, #764ba2);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .subtitle {
            color: #8e8e98;
            font-size: 15px;
            font-weight: 400;
            margin-bottom: 32px;
            line-height: 1.6;
        }
        
        .success-box {
            background: rgba(74, 222, 128, 0.04);
            border: 1px solid rgba(74, 222, 128, 0.06);
            border-radius: 20px;
            padding: 24px 20px;
            margin-bottom: 28px;
            position: relative;
            overflow: hidden;
        }
        
        .success-box::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 2px;
            background: linear-gradient(90deg, transparent, #4ade80, transparent);
            animation: shimmer 2s ease-in-out infinite;
        }
        
        @keyframes shimmer {
            0%, 100% { opacity: 0.3; }
            50% { opacity: 1; }
        }
        
        .success-box i {
            font-size: 28px;
            color: #4ade80;
            margin-bottom: 8px;
        }
        
        .success-box .main-text {
            color: #fff;
            font-size: 20px;
            font-weight: 700;
            letter-spacing: -0.3px;
        }
        
        .success-box .main-text span {
            color: #4ade80;
        }
        
        .ip-display {
            background: rgba(255,255,255,0.02);
            border: 1px solid rgba(255,255,255,0.04);
            border-radius: 14px;
            padding: 14px 18px;
            margin: 16px 0 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }
        
        .ip-display i {
            color: #667eea;
            font-size: 16px;
            opacity: 0.7;
        }
        
        .ip-display .ip {
            color: #8e8e98;
            font-size: 15px;
            font-family: 'Courier New', monospace;
            font-weight: 500;
            letter-spacing: 0.5px;
        }
        
        .ip-display .copy-btn {
            background: rgba(102, 126, 234, 0.08);
            border: none;
            color: #667eea;
            padding: 4px 12px;
            border-radius: 8px;
            font-size: 12px;
            cursor: pointer;
            transition: 0.2s;
            font-family: 'Inter', sans-serif;
        }
        
        .ip-display .copy-btn:hover {
            background: rgba(102, 126, 234, 0.15);
        }
        
        .features {
            display: flex;
            gap: 8px;
            justify-content: center;
            flex-wrap: wrap;
            margin: 20px 0 28px;
        }
        
        .features span {
            background: rgba(255,255,255,0.02);
            border: 1px solid rgba(255,255,255,0.03);
            padding: 6px 14px;
            border-radius: 10px;
            font-size: 11px;
            color: #6a6a7a;
            font-weight: 500;
            letter-spacing: 0.3px;
        }
        
        .features span i {
            margin-right: 4px;
            color: #667eea;
            font-size: 10px;
        }
        
        .btn {
            display: inline-flex;
            align-items: center;
            gap: 10px;
            padding: 16px 40px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            border: none;
            border-radius: 16px;
            color: #fff;
            font-size: 15px;
            font-weight: 700;
            font-family: 'Inter', sans-serif;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 8px 32px rgba(102, 126, 234, 0.20);
            text-decoration: none;
        }
        
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 12px 40px rgba(102, 126, 234, 0.30);
        }
        
        .btn:active {
            transform: scale(0.96);
        }
        
        .footer {
            margin-top: 28px;
            color: #1a1a2e;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 1.5px;
            text-transform: uppercase;
        }
        
        .footer span {
            color: #4ade80;
        }
        
        .toast {
            position: fixed;
            bottom: 30px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(13, 13, 26, 0.96);
            border: 1px solid rgba(102, 126, 234, 0.1);
            border-radius: 14px;
            padding: 12px 24px;
            color: #fff;
            font-size: 13px;
            font-weight: 500;
            backdrop-filter: blur(16px);
            opacity: 0;
            transition: opacity 0.4s ease;
            pointer-events: none;
            z-index: 999;
            box-shadow: 0 8px 32px rgba(0,0,0,0.5);
        }
        
        .toast.show {
            opacity: 1;
            pointer-events: auto;
        }
        
        .toast.success {
            border-color: rgba(74, 222, 128, 0.15);
        }
        
        .toast.error {
            border-color: rgba(248, 113, 113, 0.15);
        }
        
        @media (max-width: 480px) {
            .container {
                padding: 32px 20px 28px;
                border-radius: 28px;
            }
            
            .title {
                font-size: 24px;
            }
            
            .success-box .main-text {
                font-size: 17px;
            }
            
            .icon-wrapper {
                width: 60px;
                height: 60px;
            }
            
            .icon-wrapper i {
                font-size: 26px;
            }
        }
    </style>
</head>
<body>
    <div class="bg-glow"></div>
    <div class="bg-glow-2"></div>
    
    <div class="container">
        <div class="icon-wrapper">
            <i class="fas fa-meteor"></i>
        </div>
        
        <div class="badge">
            <i class="fas fa-circle" style="font-size: 6px; color: #4ade80;"></i>
            LIVE
        </div>
        
        <div class="title">
            NEXUS <span>PROXY</span>
        </div>
        
        <div class="subtitle">
            Access your proxy from anywhere
        </div>
        
        <div class="success-box">
            <i class="fas fa-check-circle"></i>
            <div class="main-text">
                NOW YOU CAN FINALLY <span>ACCESS IT!!</span>
            </div>
        </div>
        
        <div class="ip-display">
            <i class="fas fa-globe"></i>
            <span class="ip" id="serverIp">{{ server_ip }}</span>
            <button class="copy-btn" onclick="copyIp()">
                <i class="fas fa-copy"></i> Copy
            </button>
        </div>
        
        <div class="features">
            <span><i class="fas fa-shield-alt"></i> Secure</span>
            <span><i class="fas fa-bolt"></i> Fast</span>
            <span><i class="fas fa-network-wired"></i> Global</span>
            <span><i class="fas fa-moon"></i> Nexus</span>
        </div>
        
        <a href="{{ server_url }}" class="btn" target="_blank">
            <i class="fas fa-external-link-alt"></i>
            Open Proxy
        </a>
        
        <div class="footer">
            <i class="fas fa-moon"></i> <span>NEXUS</span> ENGINE
        </div>
    </div>
    
    <div class="toast" id="toast"></div>
    
    <script>
        function showToast(msg, type) {
            const t = document.getElementById('toast');
            t.textContent = msg;
            t.className = 'toast show ' + type;
            clearTimeout(t._hide);
            t._hide = setTimeout(() => t.className = 'toast', 2500);
        }
        
        function copyIp() {
            const ip = document.getElementById('serverIp').textContent;
            if (navigator.clipboard) {
                navigator.clipboard.writeText(ip).then(() => {
                    showToast('IP copied: ' + ip, 'success');
                }).catch(() => {
                    showToast('Failed to copy', 'error');
                });
            } else {
                const textArea = document.createElement('textarea');
                textArea.value = ip;
                document.body.appendChild(textArea);
                textArea.select();
                try {
                    document.execCommand('copy');
                    showToast('IP copied: ' + ip, 'success');
                } catch (err) {
                    showToast('Failed to copy', 'error');
                }
                document.body.removeChild(textArea);
            }
        }
    </script>
</body>
</html>
'''

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def get_public_ip():
    try:
        response = requests.get('https://api.ipify.org?format=json', timeout=5)
        return response.json().get('ip')
    except:
        try:
            response = requests.get('https://httpbin.org/ip', timeout=5)
            return response.json().get('origin')
        except:
            return None

@app.route('/')
def index():
    local_ip = get_local_ip()
    public_ip = get_public_ip()
    server_url = f"http://{local_ip}:{PORT}"
    
    return render_template_string(HTML, server_ip=public_ip or local_ip, server_url=server_url)

@app.route('/api/ip')
def api_ip():
    public_ip = get_public_ip()
    local_ip = get_local_ip()
    return jsonify({
        "local": local_ip,
        "public": public_ip,
        "port": PORT
    })

if __name__ == "__main__":
    local_ip = get_local_ip()
    public_ip = get_public_ip()
    
    print("=" * 50)
    print("  NEXUS PROXY")
    print("=" * 50)
    print(f"  Local: http://{local_ip}:{PORT}")
    if public_ip:
        print(f"  Public: http://{public_ip}:{PORT}")
    print("=" * 50)
    print("  Press Ctrl+C to stop")
    print("=" * 50)
    
    app.run(host="0.0.0.0", port=PORT, debug=False)