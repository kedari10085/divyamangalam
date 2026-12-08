const https = require('https');
const path = require('path');
const fs = require('fs');

const envPath = path.join(__dirname, '../.env');
if (fs.existsSync(envPath)) {
  for (const line of fs.readFileSync(envPath, 'utf8').split('\n')) {
    const trimmed = line.trim();
    if (trimmed && !trimmed.startsWith('#')) {
      const eqIdx = trimmed.indexOf('=');
      if (eqIdx > 0) {
        const k = trimmed.substring(0, eqIdx).trim();
        const v = trimmed.substring(eqIdx + 1).trim();
        if (!process.env[k]) process.env[k] = v;
      }
    }
  }
}

const token = process.env.META_ACCESS_TOKEN;
const videoUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/koti_deepotsavam_18_lingas_instagram.mp4';

const caption = `🪔 KOTI DEEPOTSAVAM SPECIAL • ALL 18 SACRED SHIVA LINGAS DARSHAN 🔱
✦ ──────────────────────── ✦
Experience a single-song Koti Deepotsavam Sacred Collage featuring authentic Garbhagriha Abhishekam, Bhasma Aarti & real temple views across all 18 Sacred Shiva Lingas:

🔱 12 Canonical Dwadasha Jyotirlingas:
01. Somnath (Prabhas Patan, Gujarat)
02. Mallikarjuna (Srisailam, AP)
03. Mahakaleshwar (Ujjain, MP)
04. Omkareshwar (Khandwa, MP)
05. Kedarnath (Rudraprayag, Uttarakhand)
06. Bhimashankar (Pune, Maharashtra)
07. Kashi Vishwanath (Varanasi, UP)
08. Trimbakeshwar (Nashik, Maharashtra)
09. Baidyanath (Deoghar, Jharkhand)
10. Nageshwar (Dwarka, Gujarat)
11. Ramanathaswamy (Rameswaram, TN)
12. Grishneshwar (Ellora, Maharashtra)

🔥 Maha Linga & 5 Pancha Bhoota Sthalas:
13. Pashupatinath (Kathmandu, Nepal)
14. Arunachaleswarar — Agni (Tiruvannamalai, TN)
15. Srikalahasteeswara — Vayu (Srikalahasti, AP)
16. Ekambareswarar — Prithvi (Kanchipuram, TN)
17. Jambukeswarar — Appu (Thiruvanaikaval, TN)
18. Thillai Nataraja — Akasa (Chidambaram, TN)

॥ ॐ नमः शिवाय • हर हर महादेव ॥
📺 Full 1080p YouTube Video: https://youtu.be/Q3xRyKTQQGI
🌐 Daily Muhurta & Vedic Calendar: divyamangalam.com

🎵 Audio Credit (CC BY): "बारह ज्योतिर्लिंगों की स्तुति" (YouTube ID: fpG3HoEM3u0)

#KotiDeepotsavam #18Jyotirlingas #12Jyotirlingas #LordShiva #ShivaAbhishekam #Somnath #Mallikarjuna #Mahakaleshwar #KashiVishwanath #Kedarnath #Arunachaleswarar #OmNamahShivaya #HarHarMahadev #DivyaMangalam`;

function req(url, method = 'GET', data = null) {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const options = {
      hostname: u.hostname,
      path: u.pathname + u.search,
      method,
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    };
    const r = https.request(options, (res) => {
      let b = '';
      res.on('data', chunk => b += chunk);
      res.on('end', () => {
        try { resolve(JSON.parse(b)); }
        catch (e) { resolve(b); }
      });
    });
    r.on('error', reject);
    if (data) r.write(data);
    r.end();
  });
}

async function publishKotiDeepotsavam18() {
  if (!token) {
    console.error('Error: META_ACCESS_TOKEN missing');
    process.exit(1);
  }
  console.log('==================================================');
  console.log('PUBLISHING KOTI DEEPOTSAVAM 18 SHIVA LINGAS TO INSTAGRAM');
  console.log('Video URL:', videoUrl);
  console.log('==================================================');

  const createUrl = 'https://graph.instagram.com/v20.0/me/media';
  const postData = new URLSearchParams({
    media_type: 'REELS',
    video_url: videoUrl,
    caption,
    share_to_feed: 'true',
    access_token: token
  }).toString();

  const initRes = await req(createUrl, 'POST', postData);
  console.log('1. Container creation:', JSON.stringify(initRes));
  if (!initRes || !initRes.id) {
    process.exit(1);
  }

  const containerId = initRes.id;
  for (let attempts = 1; attempts <= 60; attempts++) {
    await new Promise(r => setTimeout(r, 6000));
    const statusUrl = `https://graph.instagram.com/v20.0/${containerId}?fields=status_code,status,error_message&access_token=${token}`;
    const statusRes = await req(statusUrl);
    console.log(`[Poll ${attempts}/60] Status: ${statusRes.status_code || JSON.stringify(statusRes)}`);

    if (statusRes.status_code === 'FINISHED') {
      const pubUrl = 'https://graph.instagram.com/v20.0/me/media_publish';
      const pubData = new URLSearchParams({ creation_id: containerId, access_token: token }).toString();
      const pubRes = await req(pubUrl, 'POST', pubData);
      console.log('Published Post ID:', pubRes.id);

      const permUrl = `https://graph.instagram.com/v20.0/${pubRes.id}?fields=id,permalink,media_type,timestamp&access_token=${token}`;
      const finalRes = await req(permUrl);
      console.log('LIVE INSTAGRAM URL:', finalRes.permalink || `https://www.instagram.com/reel/${pubRes.id}/`);

      const logPath = path.join(__dirname, 'post_log.json');
      try {
        let logs = [];
        if (fs.existsSync(logPath)) {
          const parsed = JSON.parse(fs.readFileSync(logPath, 'utf8'));
          logs = Array.isArray(parsed) ? parsed : (parsed && typeof parsed === 'object' ? [parsed] : []);
        }
        logs.unshift({
          type: 'koti_deepotsavam_18_lingas',
          id: pubRes.id,
          permalink: finalRes.permalink,
          timestamp: finalRes.timestamp || new Date().toISOString(),
        });
        fs.writeFileSync(logPath, JSON.stringify(logs, null, 2));
      } catch (_) {}
      return;
    }

    if (statusRes.status_code === 'ERROR') {
      console.error('Processing failed:', JSON.stringify(statusRes));
      process.exit(1);
    }
  }
  console.error('Timed out polling container status');
  process.exit(1);
}

publishKotiDeepotsavam18().catch(err => {
  console.error('Fatal error:', err);
  process.exit(1);
});
