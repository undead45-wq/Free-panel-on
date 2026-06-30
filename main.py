from flask import Flask, render_template_string
import socket
import os
import subprocess
import requests

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>LUNAR OFC - About Me</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700&family=Rajdhani:wght@300;400;600&display=swap');
        
        :root {
            --primary: #00f0ff;
            --secondary: #7b2ffc;
            --dark: #0a0a12;
            --darker: #06060e;
            --glass: rgba(10, 10, 18, 0.7);
            --border: rgba(0, 240, 255, 0.15);
        }
        
        body {
            font-family: 'Rajdhani', sans-serif;
            background: var(--darker);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
            overflow-x: hidden;
            position: relative;
        }
        
        body::before {
            content: '';
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: 
                radial-gradient(circle at 20% 50%, rgba(123, 47, 252, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 80% 50%, rgba(0, 240, 255, 0.06) 0%, transparent 50%),
                radial-gradient(circle at 50% 100%, rgba(0, 240, 255, 0.03) 0%, transparent 30%);
            pointer-events: none;
            z-index: 0;
        }
        
        .grid-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-image: 
                linear-gradient(rgba(0, 240, 255, 0.02) 1px, transparent 1px),
                linear-gradient(90deg, rgba(0, 240, 255, 0.02) 1px, transparent 1px);
            background-size: 60px 60px;
            pointer-events: none;
            z-index: 0;
        }
        
        .main-container {
            position: relative;
            z-index: 1;
            width: 100%;
            max-width: 480px;
        }
        
        .card {
            background: var(--glass);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid var(--border);
            border-radius: 32px;
            padding: 40px 30px;
            box-shadow: 
                0 30px 60px rgba(0, 0, 0, 0.6),
                inset 0 1px 0 rgba(0, 240, 255, 0.05);
            transform: translateY(20px);
            opacity: 0;
            animation: cardAppear 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
            position: relative;
            overflow: hidden;
        }
        
        .card::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: conic-gradient(from 0deg at 50% 50%, 
                transparent 0%, 
                rgba(0, 240, 255, 0.03) 25%, 
                transparent 50%, 
                rgba(123, 47, 252, 0.03) 75%, 
                transparent 100%);
            animation: rotateGlow 20s linear infinite;
            pointer-events: none;
        }
        
        @keyframes rotateGlow {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        @keyframes cardAppear {
            0% {
                opacity: 0;
                transform: translateY(20px) scale(0.98);
            }
            100% {
                opacity: 1;
                transform: translateY(0) scale(1);
            }
        }
        
        .avatar-wrapper {
            position: relative;
            width: 120px;
            height: 120px;
            margin: 0 auto 24px;
        }
        
        .avatar-ring {
            position: absolute;
            inset: -4px;
            border-radius: 50%;
            padding: 2px;
            background: conic-gradient(from 0deg, var(--primary), var(--secondary), var(--primary));
            animation: spinRing 4s linear infinite;
            mask: radial-gradient(farthest-side, transparent calc(100% - 2px), #fff calc(100% - 1px));
            -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 2px), #fff calc(100% - 1px));
        }
        
        @keyframes spinRing {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .avatar {
            width: 100%;
            height: 100%;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 48px;
            color: var(--dark);
            font-weight: 700;
            position: relative;
            z-index: 1;
            box-shadow: 0 8px 32px rgba(0, 240, 255, 0.2);
            transition: transform 0.4s cubic-bezier(0.16, 1, 0.3, 1);
        }
        
        .avatar:hover {
            transform: scale(1.05);
        }
        
        .avatar i {
            filter: drop-shadow(0 0 20px rgba(0, 240, 255, 0.3));
        }
        
        .status-dot {
            position: absolute;
            bottom: 8px;
            right: 8px;
            width: 16px;
            height: 16px;
            background: #00ff88;
            border-radius: 50%;
            border: 3px solid var(--dark);
            z-index: 2;
            animation: pulseDot 2s ease-in-out infinite;
            box-shadow: 0 0 20px rgba(0, 255, 136, 0.4);
        }
        
        @keyframes pulseDot {
            0%, 100% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.2); opacity: 0.8; }
        }
        
        .title {
            text-align: center;
            margin-bottom: 8px;
        }
        
        .title h1 {
            font-family: 'Orbitron', monospace;
            font-size: 28px;
            font-weight: 700;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            letter-spacing: 2px;
            animation: shimmerText 3s ease-in-out infinite;
        }
        
        @keyframes shimmerText {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
        }
        
        .subtitle {
            text-align: center;
            color: rgba(0, 240, 255, 0.7);
            font-size: 14px;
            font-weight: 300;
            letter-spacing: 4px;
            text-transform: uppercase;
            margin-bottom: 24px;
            font-family: 'Rajdhani', sans-serif;
        }
        
        .subtitle i {
            margin: 0 6px;
            font-size: 12px;
            opacity: 0.5;
        }
        
        .divider {
            width: 60px;
            height: 2px;
            margin: 0 auto 24px;
            background: linear-gradient(90deg, transparent, var(--primary), transparent);
            animation: expandDivider 1s ease-out 0.5s both;
        }
        
        @keyframes expandDivider {
            0% { width: 0; opacity: 0; }
            100% { width: 60px; opacity: 1; }
        }
        
        .info-grid {
            display: grid;
            gap: 16px;
            margin-bottom: 28px;
        }
        
        .info-item {
            background: rgba(0, 240, 255, 0.03);
            border: 1px solid rgba(0, 240, 255, 0.06);
            border-radius: 16px;
            padding: 16px 20px;
            transition: all 0.4s cubic-bezier(0.16, 1, 0.3, 1);
            cursor: default;
            position: relative;
            overflow: hidden;
        }
        
        .info-item::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: linear-gradient(90deg, transparent, rgba(0, 240, 255, 0.03), transparent);
            transform: translateX(-100%);
            transition: transform 0.6s ease;
        }
        
        .info-item:hover::before {
            transform: translateX(100%);
        }
        
        .info-item:hover {
            border-color: rgba(0, 240, 255, 0.2);
            transform: translateX(4px);
            box-shadow: 0 4px 20px rgba(0, 240, 255, 0.05);
        }
        
        .info-label {
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 2px;
            color: rgba(0, 240, 255, 0.4);
            font-weight: 400;
            margin-bottom: 4px;
        }
        
        .info-label i {
            margin-right: 6px;
            font-size: 12px;
        }
        
        .info-value {
            font-size: 18px;
            font-weight: 600;
            color: #e0e8ff;
            font-family: 'Rajdhani', sans-serif;
            letter-spacing: 0.5px;
        }
        
        .info-value.highlight {
            color: var(--primary);
        }
        
        .info-value .ip-display {
            display: inline-block;
            font-family: 'Rajdhani', monospace;
            font-weight: 400;
            color: var(--primary);
            letter-spacing: 1px;
            background: rgba(0, 240, 255, 0.05);
            padding: 2px 12px;
            border-radius: 8px;
            border: 1px solid rgba(0, 240, 255, 0.1);
            transition: all 0.3s ease;
        }
        
        .info-value .ip-display:hover {
            background: rgba(0, 240, 255, 0.1);
            border-color: rgba(0, 240, 255, 0.3);
            box-shadow: 0 0 30px rgba(0, 240, 255, 0.05);
        }
        
        .tag-container {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin: 4px 0;
        }
        
        .tag {
            font-size: 12px;
            font-weight: 400;
            padding: 4px 14px;
            border-radius: 20px;
            background: rgba(0, 240, 255, 0.05);
            border: 1px solid rgba(0, 240, 255, 0.08);
            color: rgba(0, 240, 255, 0.7);
            letter-spacing: 0.5px;
            transition: all 0.3s ease;
            display: inline-flex;
            align-items: center;
            gap: 6px;
        }
        
        .tag i {
            font-size: 11px;
        }
        
        .tag:hover {
            background: rgba(0, 240, 255, 0.1);
            border-color: rgba(0, 240, 255, 0.2);
            transform: scale(1.02);
            color: var(--primary);
        }
        
        .bio-text {
            color: rgba(200, 210, 255, 0.6);
            font-size: 15px;
            line-height: 1.6;
            text-align: center;
            font-weight: 300;
            margin-bottom: 24px;
            padding: 16px;
            border-radius: 16px;
            background: rgba(0, 240, 255, 0.02);
            border: 1px solid rgba(0, 240, 255, 0.04);
            transition: all 0.4s ease;
        }
        
        .bio-text:hover {
            border-color: rgba(0, 240, 255, 0.08);
            background: rgba(0, 240, 255, 0.04);
        }
        
        .bio-text strong {
            color: var(--primary);
            font-weight: 600;
        }
        
        .bio-text i {
            margin: 0 4px;
            opacity: 0.6;
        }
        
        .social-links {
            display: flex;
            justify-content: center;
            gap: 12px;
            margin-top: 8px;
        }
        
        .social-link {
            padding: 8px 20px;
            border-radius: 12px;
            background: rgba(0, 240, 255, 0.04);
            border: 1px solid rgba(0, 240, 255, 0.06);
            color: rgba(200, 210, 255, 0.6);
            text-decoration: none;
            font-size: 13px;
            font-weight: 400;
            letter-spacing: 0.5px;
            transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
            font-family: 'Rajdhani', sans-serif;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }
        
        .social-link i {
            font-size: 14px;
        }
        
        .social-link:hover {
            background: rgba(0, 240, 255, 0.08);
            border-color: var(--primary);
            color: var(--primary);
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(0, 240, 255, 0.1);
        }
        
        .footer-text {
            text-align: center;
            margin-top: 20px;
            font-size: 11px;
            color: rgba(0, 240, 255, 0.15);
            letter-spacing: 3px;
            text-transform: uppercase;
            font-weight: 300;
        }
        
        .footer-text i {
            margin: 0 4px;
            font-size: 10px;
        }
        
        @media (max-width: 480px) {
            .card {
                padding: 30px 20px;
                border-radius: 24px;
            }
            
            .title h1 {
                font-size: 24px;
            }
            
            .avatar-wrapper {
                width: 100px;
                height: 100px;
            }
            
            .info-value {
                font-size: 16px;
            }
            
            .bio-text {
                font-size: 14px;
                padding: 12px;
            }
        }
        
        @media (prefers-reduced-motion: reduce) {
            * {
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.01ms !important;
            }
        }
    </style>
</head>
<body>
    <div class="grid-overlay"></div>
    <div class="main-container">
        <div class="card">
            <div class="avatar-wrapper">
                <div class="avatar-ring"></div>
                <div class="avatar">
                    <i class="fas fa-moon"></i>
                </div>
                <div class="status-dot"></div>
            </div>
            
            <div class="title">
                <h1>LUNAR OFC</h1>
            </div>
            <div class="subtitle">
                <i class="fas fa-code"></i>
                Reverse Engineering Collective
                <i class="fas fa-code"></i>
            </div>
            <div class="divider"></div>
            
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">
                        <i class="fas fa-user-astronaut"></i> Identity
                    </div>
                    <div class="info-value highlight">@zaruHereeee</div>
                </div>
                
                <div class="info-item">
                    <div class="info-label">
                        <i class="fas fa-globe"></i> Public IP
                    </div>
                    <div class="info-value">
                        <span class="ip-display" id="publicIP">
                            <i class="fas fa-spinner fa-pulse"></i> Fetching...
                        </span>
                    </div>
                </div>
                
                <div class="info-item">
                    <div class="info-label">
                        <i class="fas fa-crosshairs"></i> Focus
                    </div>
                    <div class="info-value">
                        <div class="tag-container">
                            <span class="tag"><i class="fas fa-gamepad"></i> Game RE</span>
                            <span class="tag"><i class="fas fa-microchip"></i> Memory Analysis</span>
                            <span class="tag"><i class="fas fa-shield-alt"></i> Anti-Cheat Bypass</span>
                            <span class="tag"><i class="fas fa-wrench"></i> Modding</span>
                        </div>
                    </div>
                </div>
                
                <div class="info-item">
                    <div class="info-label">
                        <i class="fas fa-tools"></i> Tools
                    </div>
                    <div class="info-value">
                        <div class="tag-container">
                            <span class="tag"><i class="fas fa-skull"></i> IDA Pro</span>
                            <span class="tag"><i class="fas fa-dragon"></i> Ghidra</span>
                            <span class="tag"><i class="fas fa-cog"></i> Cheat Engine</span>
                            <span class="tag"><i class="fas fa-bug"></i> x64dbg</span>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="bio-text">
                <i class="fas fa-quote-left"></i>
                <strong>LUNAR OFC</strong> 
                <i class="fas fa-arrow-right"></i>
                A collective of gamers &amp; reverse engineers 
                pushing the boundaries of game internals. We explore, analyze, and innovate 
                in the shadows of the digital frontier.
                <i class="fas fa-quote-right"></i>
            </div>
            
            <div class="social-links">
                <a href="#" class="social-link">
                    <i class="fab fa-github"></i> GitHub
                </a>
                <a href="#" class="social-link">
                    <i class="fab fa-discord"></i> Discord
                </a>
                <a href="#" class="social-link">
                    <i class="fab fa-x-twitter"></i> Twitter
                </a>
            </div>
            
            <div class="footer-text">
                <i class="fas fa-moon"></i>
                LUNAR OFC · 2026
                <i class="fas fa-moon"></i>
            </div>
        </div>
    </div>
    
    <script>
        (function() {
            const ipElement = document.getElementById('publicIP');
            
            function fetchIP() {
                ipElement.innerHTML = '<i class="fas fa-spinner fa-pulse"></i> Fetching...';
                
                fetch('https://api.ipify.org?format=json')
                    .then(response => response.json())
                    .then(data => {
                        if (data.ip) {
                            ipElement.innerHTML = data.ip;
                        } else {
                            ipElement.innerHTML = '127.0.0.1';
                        }
                    })
                    .catch(() => {
                        fetch('https://api.ip.sb/ip')
                            .then(res => res.text())
                            .then(ip => {
                                ipElement.innerHTML = ip.trim();
                            })
                            .catch(() => {
                                ipElement.innerHTML = '127.0.0.1';
                            });
                    });
            }
            
            fetchIP();
            
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        entry.target.style.animationPlayState = 'running';
                    }
                });
            });
            
            document.querySelectorAll('.info-item, .tag, .social-link').forEach(el => {
                el.style.animationPlayState = 'paused';
                observer.observe(el);
            });
            
            setTimeout(() => {
                document.querySelectorAll('.info-item, .tag, .social-link').forEach(el => {
                    el.style.animationPlayState = 'running';
                });
            }, 100);
        })();
    </script>
</body>
</html>
"""

def get_public_ip():
    try:
        response = requests.get('https://api.ipify.org', timeout=5)
        return response.text.strip()
    except:
        try:
            response = requests.get('https://api.ip.sb/ip', timeout=5)
            return response.text.strip()
        except:
            try:
                result = subprocess.run(['curl', '-s', 'https://api.ipify.org'], capture_output=True, text=True, timeout=5)
                return result.stdout.strip()
            except:
                return None

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

if __name__ == '__main__':
    port = 7676
    host = '0.0.0.0'
    
    print("\n" + "="*60)
    print("🌙 LUNAR OFC - About Me Server")
    print("="*60)
    
    public_ip = get_public_ip()
    
    print(f"📍 Local URL: http://localhost:{port}")
    print(f"📍 Local Network: http://{socket.gethostbyname(socket.gethostname())}:{port}")
    
    if public_ip and public_ip != '127.0.0.1':
        print(f"🌐 Public IP: {public_ip}")
        print(f"🌍 External URL: http://{public_ip}:{port}")
        print("\n📱 You can access this page from any network using the External URL above")
        print("⚠️  Make sure your router forwards port 7676 if behind NAT")
    else:
        print("❌ Public IP: Not accessible (check internet connection)")
        print("💡 Use ngrok or similar service for external access")
    
    print("="*60)
    print("🚀 Server starting... Press Ctrl+C to stop\n")
    
    app.run(host=host, port=port, debug=False, threaded=True)