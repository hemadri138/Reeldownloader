from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import yt_dlp
import os
import re
from urllib.parse import urlparse

app = Flask(__name__)
CORS(app)  # Allow frontend calls (e.g., from HTML/JS)

# Folder for downloaded files (if you enable full download)
DOWNLOAD_DIR = 'downloads'
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Basic Instagram URL validator
def is_instagram_reel(url):
    pattern = r'https?://(www\.)?instagram\.com/reel/[A-Za-z0-9_-]+/?'
    return bool(re.match(pattern, url))

@app.route('/')
def home():
    return jsonify({"message": "Reel Downloader API is running! POST to /download with {'url': 'instagram_reel_url'}"})

@app.route('/download', methods=['POST'])
def download_reel():
    try:
        data = request.get_json()
        if not data or 'url' not in data:
            return jsonify({"error": "Missing 'url' in request body"}), 400
        
        url = data['url'].strip()
        if not is_instagram_reel(url):
            return jsonify({"error": "Invalid Instagram Reel URL. Must be like: https://www.instagram.com/reel/ABC123/"}), 400
        
        # yt-dlp config: Extract video URL only (no download)
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,  # Get full info
            'format': 'best[ext=mp4]',  # Prefer MP4
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract info
            info = ydl.extract_info(url, download=False)
            
            # Grab the direct video URL (highest quality MP4)
            if 'formats' in info:
                video_url = next((f['url'] for f in info['formats'] 
                                if f.get('ext') == 'mp4' and f.get('height') >= 720), None)
            else:
                video_url = info.get('url')  # Fallback
            
            if not video_url:
                return jsonify({"error": "Could not extract video URL. Try again later (Instagram changes often)."}), 500
            
            # Optional: Download to server and serve file (uncomment below)
            # filename = f"reel_{info.get('id', 'unknown')}.mp4"
            # ydl.download([url])  # This downloads to current dir
            # full_path = os.path.join(DOWNLOAD_DIR, filename)
            # return send_from_directory(DOWNLOAD_DIR, filename, as_attachment=True)
            
            return jsonify({
                "success": True,
                "title": info.get('title', 'Unknown Reel'),
                "video_url": video_url,  # Direct link—browser can download this
                "thumbnail": info.get('thumbnail', None)
            })
    
    except yt_dlp.DownloadError as e:
        return jsonify({"error": f"Download failed: {str(e)} (Instagram might be blocking)"}), 500
    except Exception as e:
        return jsonify({"error": f"Unexpected error: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)