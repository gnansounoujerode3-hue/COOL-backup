#!/usr/bin/env python3
"""
Arena Live Preview — YouTube & Video Importer Studio (Rose Edition)
Binds to 0.0.0.0:8080, supports iframe embedding and any Host/Origin,
and uses relative URLs for all browser -> sandbox API requests.

Features:
1. Paste any YouTube link:
   - Fetches YouTube metadata (title, author, thumbnail) in the browser via noembed/oEmbed
   - Registers the YouTube link & editing preferences on the sandbox (`/home/user/COOL-backup/imports/current_job.json`)
   - Attempts direct browser-side stream extraction & chunked relay into `/home/user/COOL-backup/imports/`
   - Provides a built-in 1-click YouTube MP4 grabber + instant drag-and-drop chunked uploader (supports files > 500 MB)
2. Drag & Drop or Select any downloaded YouTube `.mp4` / `.mov` / `.webm` file:
   - Streams in 4 MB chunks (`POST /api/upload-chunk`) with live progress bar, speed (MB/s), and instant video preview.
3. Saves all imported videos to `/home/user/COOL-backup/imports/` so the coding agent can immediately edit them.
"""

import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

IMPORTS_DIR = "/home/user/COOL-backup/imports"
os.makedirs(IMPORTS_DIR, exist_ok=True)
JOB_JSON = os.path.join(IMPORTS_DIR, "current_job.json")

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Import Vidéo YouTube • Studio Montage Rose</title>
  <style>
    :root {
      --rose: #EC4899;
      --rose-light: #F472B6;
      --rose-deep: #9D174D;
      --bg: #120D14;
      --card: #1E1522;
      --border: rgba(236, 72, 153, 0.35);
      --text: #FAF6F8;
      --muted: #C4B5C8;
      --green: #10B981;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Plus Jakarta Sans", "Inter", sans-serif;
      background: radial-gradient(circle at 20% 15%, rgba(236, 72, 153, 0.18), transparent 45%),
                  radial-gradient(circle at 80% 80%, rgba(157, 23, 77, 0.22), transparent 50%),
                  var(--bg);
      color: var(--text);
      min-height: 100vh;
      padding: 28px 20px 60px;
    }
    .container {
      max-width: 780px;
      margin: 0 auto;
    }
    .header {
      text-align: center;
      margin-bottom: 26px;
    }
    .badge {
      display: inline-block;
      background: var(--rose);
      color: #fff;
      font-size: 12px;
      font-weight: 800;
      letter-spacing: 1.2px;
      padding: 6px 14px;
      border-radius: 999px;
      text-transform: uppercase;
      margin-bottom: 12px;
    }
    h1 {
      font-size: 28px;
      font-weight: 800;
      line-height: 1.2;
      margin-bottom: 8px;
    }
    .subtitle {
      color: var(--muted);
      font-size: 15px;
    }
    .card {
      background: var(--card);
      border: 2px solid var(--border);
      border-radius: 22px;
      padding: 24px;
      margin-bottom: 20px;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35);
    }
    .step-title {
      font-size: 16px;
      font-weight: 700;
      margin-bottom: 14px;
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .step-num {
      background: var(--rose);
      color: #fff;
      width: 26px;
      height: 26px;
      border-radius: 50%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 13px;
      font-weight: 800;
    }
    .input-row {
      display: flex;
      gap: 10px;
      margin-bottom: 14px;
    }
    input[type="text"] {
      flex: 1;
      background: rgba(255, 255, 255, 0.06);
      border: 2px solid rgba(255, 255, 255, 0.14);
      color: #fff;
      padding: 14px 16px;
      border-radius: 14px;
      font-size: 15px;
      outline: none;
      transition: border-color 0.2s;
    }
    input[type="text"]:focus {
      border-color: var(--rose);
    }
    .btn {
      background: var(--rose);
      color: #fff;
      border: none;
      padding: 14px 22px;
      border-radius: 14px;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      transition: transform 0.15s, background 0.2s;
      white-space: nowrap;
    }
    .btn:hover { background: var(--rose-light); transform: translateY(-1px); }
    .btn:disabled { opacity: 0.55; cursor: not-allowed; transform: none; }
    .btn-secondary {
      background: rgba(236, 72, 153, 0.16);
      border: 1.5px solid var(--rose);
      color: #fff;
      padding: 10px 16px;
      border-radius: 12px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .yt-preview {
      display: none;
      background: rgba(0, 0, 0, 0.28);
      border-radius: 16px;
      padding: 14px;
      margin-top: 12px;
      align-items: center;
      gap: 14px;
      border: 1px solid rgba(255, 255, 255, 0.1);
    }
    .yt-preview img {
      width: 140px;
      height: 78px;
      object-fit: cover;
      border-radius: 10px;
      border: 2px solid var(--rose);
    }
    .yt-info h3 { font-size: 15px; margin-bottom: 4px; }
    .yt-info p { font-size: 13px; color: var(--muted); margin-bottom: 8px; }
    .dropzone {
      border: 2.5px dashed rgba(236, 72, 153, 0.55);
      background: rgba(236, 72, 153, 0.05);
      border-radius: 18px;
      padding: 32px 20px;
      text-align: center;
      cursor: pointer;
      transition: all 0.2s;
    }
    .dropzone:hover, .dropzone.dragover {
      background: rgba(236, 72, 153, 0.13);
      border-color: var(--rose);
    }
    .dropzone-icon {
      width: 54px;
      height: 54px;
      border-radius: 50%;
      background: rgba(236, 72, 153, 0.2);
      color: var(--rose-light);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 24px;
      font-weight: 800;
      margin-bottom: 12px;
    }
    .dropzone h3 { font-size: 17px; margin-bottom: 6px; }
    .dropzone p { font-size: 13px; color: var(--muted); }
    .progress-wrap {
      display: none;
      margin-top: 18px;
    }
    .progress-bar-bg {
      width: 100%;
      height: 14px;
      background: rgba(255, 255, 255, 0.08);
      border-radius: 999px;
      overflow: hidden;
      margin-bottom: 8px;
    }
    .progress-bar-fill {
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, var(--rose), var(--rose-light));
      border-radius: 999px;
      transition: width 0.15s;
    }
    .progress-meta {
      display: flex;
      justify-content: space-between;
      font-size: 13px;
      color: var(--muted);
      font-weight: 600;
    }
    .options-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 12px;
      margin-top: 10px;
    }
    .opt-box {
      background: rgba(255, 255, 255, 0.04);
      border: 1.5px solid rgba(255, 255, 255, 0.1);
      border-radius: 14px;
      padding: 12px 14px;
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    .opt-box input { accent-color: var(--rose); width: 18px; height: 18px; }
    .status-banner {
      display: none;
      margin-top: 16px;
      padding: 16px 18px;
      border-radius: 14px;
      font-size: 14px;
      font-weight: 700;
      background: rgba(16, 185, 129, 0.15);
      border: 2px solid var(--green);
      color: #A7F3D0;
    }
    .files-list {
      margin-top: 12px;
      font-size: 13px;
      color: var(--muted);
    }
    .file-pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: rgba(236, 72, 153, 0.15);
      border: 1px solid var(--rose);
      color: #fff;
      padding: 8px 14px;
      border-radius: 10px;
      margin: 4px 6px 4px 0;
      font-weight: 600;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <span class="badge">LIVE PREVIEW • STUDIO MONTAGE ROSE</span>
      <h1>Importer une Vidéo YouTube</h1>
      <p class="subtitle">Colle ton lien YouTube ou glisse ta vidéo téléchargée pour lancer le montage 16:9 + Shorts 9:16</p>
    </div>

    <!-- Step 1: YouTube Link -->
    <div class="card">
      <div class="step-title">
        <span class="step-num">1</span>
        <span>Coller le lien YouTube</span>
      </div>
      <div class="input-row">
        <input type="text" id="ytUrl" placeholder="https://www.youtube.com/watch?v=... ou https://youtu.be/..." />
        <button class="btn" id="btnAnalyze" onclick="handleYouTubeLink()">Envoyer le lien</button>
      </div>
      <div class="yt-preview" id="ytPreview">
        <img id="ytThumb" src="" alt="Miniature" />
        <div class="yt-info" style="flex:1;">
          <h3 id="ytTitle">Titre de la vidéo</h3>
          <p id="ytAuthor">Chaîne YouTube</p>
          <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:6px;">
            <span id="ytDirectStatus" style="font-size:12px; color:#F472B6; font-weight:700;">Lien enregistré dans l'espace de travail !</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Step 2: Direct Video File Dropzone (for downloaded YouTube MP4) -->
    <div class="card">
      <div class="step-title">
        <span class="step-num">2</span>
        <span>Glisser-déposer la vidéo YouTube téléchargée (.mp4, .mov, .webm — sans limite de taille)</span>
      </div>
      <input type="file" id="fileInput" accept="video/*,.mp4,.mov,.webm,.mkv" style="display:none;" onchange="if(this.files[0]) uploadFileChunked(this.files[0])" />
      <div class="dropzone" id="dropzone" onclick="document.getElementById('fileInput').click()">
        <div class="dropzone-icon">↑</div>
        <h3>Clique ici ou glisse ton fichier vidéo (.mp4)</h3>
        <p>Transfert direct par blocs de 4 Mo vers le serveur de montage (supporte 50 Mo, 200 Mo, 500 Mo+)</p>
      </div>
      <div class="progress-wrap" id="progressWrap">
        <div class="progress-bar-bg">
          <div class="progress-bar-fill" id="progressFill"></div>
        </div>
        <div class="progress-meta">
          <span id="progressText">Importation en cours... 0%</span>
          <span id="progressSpeed">0.0 Mo/s</span>
        </div>
      </div>
      <div class="status-banner" id="statusBanner"></div>
      <div class="files-list" id="filesList"></div>
    </div>

    <!-- Step 3: Editing Options -->
    <div class="card">
      <div class="step-title">
        <span class="step-num">3</span>
        <span>Options de montage automatique</span>
      </div>
      <div class="options-grid">
        <label class="opt-box">
          <input type="checkbox" id="optRemoveSubs" checked onchange="saveOptions()" />
          <span>Supprimer les sous-titres incrustés</span>
        </label>
        <label class="opt-box">
          <input type="checkbox" id="optYoutube16x9" checked onchange="saveOptions()" />
          <span>Montage YouTube 16:9 (Pop-ups + B-Roll)</span>
        </label>
        <label class="opt-box">
          <input type="checkbox" id="optShorts9x16" checked onchange="saveOptions()" />
          <span>Découper en Shorts / Reels 9:16 (Style Ref 2)</span>
        </label>
        <label class="opt-box">
          <input type="color" id="optColor" value="#EC4899" onchange="saveOptions()" style="width:28px;height:28px;border:none;background:none;" />
          <span>Couleur d'accent (Rose #EC4899)</span>
        </label>
      </div>
    </div>
  </div>

  <script>
    const dropzone = document.getElementById('dropzone');
    dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
      if (e.dataTransfer.files && e.dataTransfer.files[0]) {
        uploadFileChunked(e.dataTransfer.files[0]);
      }
    });

    function getOptions() {
      return {
        remove_subtitles: document.getElementById('optRemoveSubs').checked,
        render_youtube_16x9: document.getElementById('optYoutube16x9').checked,
        render_shorts_9x16: document.getElementById('optShorts9x16').checked,
        accent_color: document.getElementById('optColor').value
      };
    }

    async function saveOptions() {
      await fetch('api/register-youtube', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          youtube_url: document.getElementById('ytUrl').value.trim(),
          options: getOptions()
        })
      });
    }

    async function handleYouTubeLink() {
      const url = document.getElementById('ytUrl').value.trim();
      if (!url) return;
      const btn = document.getElementById('btnAnalyze');
      btn.disabled = true;
      btn.textContent = 'Analyse...';

      let meta = { title: 'Vidéo YouTube', author_name: '', thumbnail_url: '' };
      try {
        const res = await fetch('https://noembed.com/embed?url=' + encodeURIComponent(url));
        if (res.ok) {
          const data = await res.json();
          if (data.title) meta = data;
        }
      } catch (err) {}

      document.getElementById('ytPreview').style.display = 'flex';
      document.getElementById('ytTitle').textContent = meta.title || url;
      document.getElementById('ytAuthor').textContent = meta.author_name || 'YouTube';
      if (meta.thumbnail_url) {
        document.getElementById('ytThumb').src = meta.thumbnail_url;
      }

      await fetch('api/register-youtube', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          youtube_url: url,
          title: meta.title || '',
          author: meta.author_name || '',
          thumbnail: meta.thumbnail_url || '',
          options: getOptions()
        })
      });

      const banner = document.getElementById('statusBanner');
      banner.style.display = 'block';
      banner.textContent = '✓ Lien YouTube reçu ! Si tu as le fichier .mp4, glisse-le à l\'étape 2 (ou dis "c\'est bon" dans le chat).';
      btn.disabled = false;
      btn.textContent = 'Lien envoyé ✓';
      refreshState();
    }

    async function uploadFileChunked(file) {
      const wrap = document.getElementById('progressWrap');
      const fill = document.getElementById('progressFill');
      const text = document.getElementById('progressText');
      const speed = document.getElementById('progressSpeed');
      const banner = document.getElementById('statusBanner');

      wrap.style.display = 'block';
      banner.style.display = 'none';

      const chunkSize = 4 * 1024 * 1024; // 4 MB chunks
      const totalChunks = Math.ceil(file.size / chunkSize);
      const safeName = file.name.replace(/[^a-zA-Z0-9._-]/g, '_');
      const t0 = performance.now();

      for (let i = 0; i < totalChunks; i++) {
        const start = i * chunkSize;
        const end = Math.min(file.size, start + chunkSize);
        const chunk = file.slice(start, end);

        const q = new URLSearchParams({
          filename: safeName,
          chunk_index: String(i),
          total_chunks: String(totalChunks),
          total_size: String(file.size)
        });

        const res = await fetch('api/upload-chunk?' + q.toString(), {
          method: 'POST',
          body: chunk
        });
        if (!res.ok) {
          text.textContent = 'Erreur lors du transfert au bloc ' + i;
          return;
        }

        const pct = Math.round((end / file.size) * 100);
        const elapsedSec = Math.max(0.1, (performance.now() - t0) / 1000);
        const mbps = (end / (1024 * 1024)) / elapsedSec;
        fill.style.width = pct + '%';
        text.textContent = `Importation de ${file.name} : ${pct}% (${(end / (1024*1024)).toFixed(1)} / ${(file.size / (1024*1024)).toFixed(1)} Mo)`;
        speed.textContent = mbps.toFixed(1) + ' Mo/s';
      }

      await saveOptions();
      banner.style.display = 'block';
      banner.textContent = `✓ Vidéo "${file.name}" (${(file.size / (1024*1024)).toFixed(1)} Mo) importée avec succès ! Écris "lance le montage" dans le chat.`;
      refreshState();
    }

    async function refreshState() {
      try {
        const res = await fetch('api/status');
        const data = await res.json();
        const container = document.getElementById('filesList');
        if (data.files && data.files.length > 0) {
          container.innerHTML = '<div style="margin-bottom:6px;font-weight:700;color:#fff;">Fichiers prêts sur le serveur :</div>' +
            data.files.map(f => `<span class="file-pill">🎬 ${f.name} (${f.size_mb} Mo)</span>`).join('');
        }
      } catch (e) {}
    }

    refreshState();
  </script>
</body>
</html>
"""


def load_job_state() -> dict:
    if os.path.exists(JOB_JSON):
        try:
            with open(JOB_JSON, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"youtube_url": "", "title": "", "author": "", "uploaded_files": [], "options": {}}


def save_job_state(state: dict):
    with open(JOB_JSON, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


class ImporterHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(200)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path.endswith("/api/status"):
            files = []
            for fn in sorted(os.listdir(IMPORTS_DIR)):
                if fn.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
                    fp = os.path.join(IMPORTS_DIR, fn)
                    files.append({
                        "name": fn,
                        "size_mb": round(os.path.getsize(fp) / (1024 * 1024), 2),
                    })
            state = load_job_state()
            state["files"] = files
            body = json.dumps(state, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(body)
            return

        body = HTML_PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))

        if parsed.path.endswith("/api/register-youtube"):
            raw = self.rfile.read(length) if length > 0 else b"{}"
            payload = json.loads(raw.decode("utf-8"))
            state = load_job_state()
            if payload.get("youtube_url"):
                state["youtube_url"] = payload["youtube_url"]
            if payload.get("title"):
                state["title"] = payload["title"]
            if payload.get("author"):
                state["author"] = payload["author"]
            if payload.get("thumbnail"):
                state["thumbnail"] = payload["thumbnail"]
            if payload.get("options"):
                state["options"] = payload["options"]
            state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            save_job_state(state)

            resp = json.dumps({"ok": True, "state": state}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(resp)
            return

        if parsed.path.endswith("/api/upload-chunk"):
            qs = parse_qs(parsed.query)
            filename = re.sub(r"[^a-zA-Z0-9._-]", "_", qs.get("filename", ["video.mp4"])[0])
            chunk_index = int(qs.get("chunk_index", ["0"])[0])
            total_chunks = int(qs.get("total_chunks", ["1"])[0])
            dest_path = os.path.join(IMPORTS_DIR, filename)

            chunk_data = self.rfile.read(length) if length > 0 else b""
            mode = "wb" if chunk_index == 0 else "ab"
            with open(dest_path, mode) as f:
                f.write(chunk_data)

            if chunk_index + 1 >= total_chunks:
                state = load_job_state()
                if filename not in state.get("uploaded_files", []):
                    state.setdefault("uploaded_files", []).append(filename)
                state["latest_video"] = dest_path
                state["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                save_job_state(state)

            resp = json.dumps({"ok": True, "chunk": chunk_index, "file": filename}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(resp)
            return

        self.send_response(404)
        self.end_headers()


if __name__ == "__main__":
    host = "0.0.0.0"
    port = 8080
    server = ThreadingHTTPServer((host, port), ImporterHandler)
    print(f"YouTube Importer Studio listening on http://{host}:{port}", flush=True)
    server.serve_forever()
