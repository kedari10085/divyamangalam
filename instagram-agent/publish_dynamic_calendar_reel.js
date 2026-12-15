const https = require('https');
const path = require('path');
const fs = require('fs');

// Load .env
const envPath = path.join(__dirname, '../.env');
if (fs.existsSync(envPath)) {
  const envContent = fs.readFileSync(envPath, 'utf8');
  for (const line of envContent.split('\n')) {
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

function req(url, method = 'GET', data = null) {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const options = {
      hostname: u.hostname,
      path: u.pathname + u.search,
      method: method,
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

const WEEKDAY_DEITIES = [
  { day: 'Sunday', vara: 'Ravivara', deity: 'Lord Surya Narayana', rahu: '04:30 PM – 06:00 PM', yama: '12:00 PM – 01:30 PM', mantra: 'ॐ घृणिः सूर्याय नमः' },
  { day: 'Monday', vara: 'Somavara', deity: 'Lord Shiva (Someshwara)', rahu: '07:30 AM – 09:00 AM', yama: '10:30 AM – 12:00 PM', mantra: 'ॐ नमः शिवाय' },
  { day: 'Tuesday', vara: 'Mangalavara', deity: 'Lord Hanuman (Veer Bajrangbali)', rahu: '03:00 PM – 04:30 PM', yama: '09:00 AM – 10:30 AM', mantra: 'ॐ हं हनुमते नमः' },
  { day: 'Wednesday', vara: 'Budhavara', deity: 'Lord Ganesha (Vighnaharta)', rahu: '12:00 PM – 01:30 PM', yama: '07:30 AM – 09:00 AM', mantra: 'ॐ गं गणपतये नमः' },
  { day: 'Thursday', vara: 'Guruvara', deity: 'Lord Vishnu / Jagadguru', rahu: '01:30 PM – 03:00 PM', yama: '01:30 PM – 03:00 PM', mantra: 'ॐ नमो भगवते वासुदेवाय' },
  { day: 'Friday', vara: 'Shukravara', deity: 'Maa Durga & Mahalakshmi', rahu: '10:30 AM – 12:00 PM', yama: '03:00 PM – 04:30 PM', mantra: 'ॐ श्रीं महालक्ष्म्यै नमः' },
  { day: 'Saturday', vara: 'Shanivara', deity: 'Lord Venkateswara & Shani Dev', rahu: '09:00 AM – 10:30 AM', yama: '04:30 PM – 06:00 PM', mantra: 'ॐ शं शनैश्चराय नमः' }
];

const { execFileSync } = require('child_process');

function getISTDateString() {
  const now = new Date();
  const ist = new Date(now.getTime() + (now.getTimezoneOffset() * 60000) + 5.5 * 3600000);
  return `${ist.getFullYear()}-${String(ist.getMonth() + 1).padStart(2, '0')}-${String(ist.getDate()).padStart(2, '0')}`;
}

function buildDynamicCaption(targetDateStr) {
  const d = new Date(targetDateStr + 'T08:30:00+05:30');
  const dayOfWeek = d.getDay();
  const cfg = WEEKDAY_DEITIES[dayOfWeek];

  // Attempt to read live JSON metadata if generated, else fetch live from divyamangalam.com
  let livePanchang = null;
  const pJsonDate = path.join(__dirname, `../images/panchang_${targetDateStr}.json`);
  const pJsonToday = path.join(__dirname, `../images/panchang_today.json`);
  try {
    if (fs.existsSync(pJsonDate)) {
      livePanchang = JSON.parse(fs.readFileSync(pJsonDate, 'utf8'));
    } else if (fs.existsSync(pJsonToday)) {
      const candidate = JSON.parse(fs.readFileSync(pJsonToday, 'utf8'));
      if (candidate?.date_str === targetDateStr) livePanchang = candidate;
    }
  } catch (e) {}

  if (!livePanchang || livePanchang.city !== 'nellore' || !livePanchang.investment || !livePanchang.speciality) {
    try {
      const bridge = path.join(__dirname, '../scripts/fetch_divyamangalam_panchang.js');
      const raw = execFileSync('node', [bridge, targetDateStr, 'nellore'], { encoding: 'utf8', timeout: 15000 });
      const siteData = JSON.parse(raw);
      livePanchang = { ...(livePanchang || {}), ...siteData };
      if (siteData.tithi_live) livePanchang.tithi = siteData.tithi_live;
      if (siteData.nakshatra_live) livePanchang.nakshatra = siteData.nakshatra_live;
      if (siteData.yoga_live) livePanchang.yoga = siteData.yoga_live;
    } catch (e) {}
  }

  const abhijit = livePanchang?.abhijit || 'Check divyamangalam.com';
  const brahma = livePanchang?.brahma_muhurta || 'Check divyamangalam.com';
  const vijaya = livePanchang?.vijaya_muhurta || 'Check divyamangalam.com';
  const amrit = livePanchang?.amrit_kaal || 'Check divyamangalam.com';
  const godhuli = livePanchang?.godhuli_muhurta || 'Evening Sunset Window';
  const rahu = livePanchang?.rahu_kaal || cfg.rahu;
  const yama = livePanchang?.yamagandam || cfg.yama;
  const gulika = livePanchang?.gulika || 'Check divyamangalam.com';
  const sr = livePanchang?.sunrise ? ` | 🌅 Sunrise: ${livePanchang.sunrise} | 🌇 Sunset: ${livePanchang.sunset}` : '';
  const tithi = livePanchang?.tithi ? `\n📜 Tithi: ${livePanchang.tithi}` : '';
  const nakshatra = livePanchang?.nakshatra ? `\n⭐ Nakshatra: ${livePanchang.nakshatra}` : '';
  const yoga = livePanchang?.yoga ? ` | 🔮 Yoga: ${livePanchang.yoga}` : '';
  const karana = livePanchang?.karana ? ` | 🌗 Karana: ${livePanchang.karana}` : '';
  const moonRashi = livePanchang?.moon_rashi ? `\n🌙 Moon Rashi: ${livePanchang.moon_rashi}` : '';
  const dayScore = livePanchang?.overall_score != null ? ` | ✨ Day Score: ${livePanchang.overall_score}/100` : '';
  const chogGood = Array.isArray(livePanchang?.choghadiya_good) && livePanchang.choghadiya_good.length
    ? `\n• 💎 Good Choghadiya: ${livePanchang.choghadiya_good.map(c => `${c.label} (${c.range})`).join(', ')}`
    : '';
  const actsList = Array.isArray(livePanchang?.actions) ? livePanchang.actions : [];
  const actionsBlock = actsList.length
    ? `\n\n🎯 ACTION SUITABILITY GUIDE:\n${actsList.map(a => `• ${a.name} [${a.status === 'shubh' ? 'Auspicious' : 'Caution'}]: ${a.bestTime}${a.id === 'travel' && a.note ? ` — ${a.note}` : ''}`).join('\n')}`
    : (livePanchang?.disha_shool ? `\n• 🧭 Disha Shool: ${livePanchang.disha_shool}` : '');
  const specTitle = livePanchang?.speciality?.title || `${cfg.vara} Sacred Devotional Observance`;
  const specDetail = livePanchang?.speciality?.detail || '';
  const invVerdict = livePanchang?.investment?.verdict || 'Check Abhijit & Choghadiya Windows';
  const invWindow = livePanchang?.investment?.best_window || abhijit;
  const invGold = livePanchang?.investment?.gold_rating || 'Check Muhurat';
  const invProp = livePanchang?.investment?.property_rating || 'Check Muhurat';
  const invDeals = livePanchang?.investment?.business_rating || 'Check Muhurat';

  return `🕉️ Divya Mangalam — Complete Live Vedic Calendar (divyamangalam.com)
📅 ${targetDateStr} • ${cfg.vara} (${cfg.day})${sr}
🙏 Presiding Deity: ${cfg.deity} • ${cfg.mantra}${tithi}${nakshatra}${yoga}${karana}${moonRashi}${dayScore}

🌟 TODAY'S SPECIALITY:
• ${specTitle}${specDetail && specDetail !== specTitle ? `\n• ${specDetail}` : ''}

✦ ──────────────────────── ✦
✨ SHUBH MUHURAT (AUSPICIOUS WINDOWS):
• 🌅 Brahma Muhurta: ${brahma} (Meditation & Sadhana)
• ☀️ Abhijit Muhurta: ${abhijit} (Supreme midday window)
• 🏆 Vijaya Muhurta: ${vijaya} | 🍯 Amrit: ${amrit}
• 🌆 Godhuli Muhurta: ${godhuli}${chogGood}

💰 GOOD TIME TO INVEST TODAY (${invVerdict}):
• ⏰ Best Invest Windows: ${invWindow}
• 🪙 Gold/Bullion: ${invGold}
• 🏢 Property/Land: ${invProp}
• 💼 Business/Deals: ${invDeals}${actionsBlock}

⚠️ ASHUBH KAAL (STRICTLY AVOID NEW INVESTMENTS & CONTRACTS):
• 🚫 Rahu Kaal: ${rahu}
• ⏳ Yamagandam: ${yama}
• 🌘 Gulika Kalam: ${gulika}

🌐 Live 10-Year Vedic Clock, Full Muhurat & Choghadiya: https://divyamangalam.com
🔔 Daily Panchang, Rashi & Action Timings • Follow @divyamangalam.info

#DailyPanchang #VedicCalendar #ShubhMuhurat #InvestmentTiming #RahuKaal #AbhijitMuhurta #DivyaMangalam #SanatanaDharma #HinduPanchang #${cfg.day}Vibes`;
}

async function publishDynamicCalendarReel(dateStr, videoRawUrl, captionText = null) {
  const stopFlag = path.join(__dirname, '../STOP_AUTOMATION');
  if (fs.existsSync(stopFlag)) {
    console.log('🛑 STOP_AUTOMATION flag active — Instagram Reel publishing is paused per user request.');
    return null;
  }

  if (!captionText) {
    captionText = buildDynamicCaption(dateStr);
  }

  console.log("==================================================");
  console.log(`🕉️ Publishing Daily Calendar Reel (${dateStr}) to Instagram...`);
  console.log("Video URL:", videoRawUrl);
  console.log("Caption Length:", captionText.length, "characters");
  console.log("==================================================");

  // Step 1: Create Reel Container via Instagram Graph API
  const createUrl = `https://graph.instagram.com/v20.0/me/media`;
  const postData = new URLSearchParams({
    media_type: 'REELS',
    video_url: videoRawUrl,
    caption: captionText,
    share_to_feed: 'true',
    access_token: token
  }).toString();

  const initRes = await req(createUrl, 'POST', postData);
  console.log('1. Container creation response:', JSON.stringify(initRes));

  if (!initRes || !initRes.id) {
    console.error('Failed to create container:', initRes);
    return null;
  }

  const containerId = initRes.id;
  console.log(`2. Polling Reel encoding status for Container ID: ${containerId}`);

  // Step 2: Poll status
  let attempts = 0;
  while (attempts < 30) {
    await new Promise(r => setTimeout(r, 6000));
    attempts++;
    const statusUrl = `https://graph.instagram.com/v20.0/${containerId}?fields=status_code,status,error_message&access_token=${token}`;
    const statusRes = await req(statusUrl);
    console.log(`[Poll ${attempts}] Status: ${statusRes.status_code || JSON.stringify(statusRes)}`);

    if (statusRes.status_code === 'FINISHED') {
      console.log('3. Publishing Reel container to feed...');
      const publishUrl = `https://graph.instagram.com/v20.0/me/media_publish`;
      const pubData = new URLSearchParams({
        creation_id: containerId,
        access_token: token
      }).toString();
      const pubRes = await req(publishUrl, 'POST', pubData);
      console.log('SUCCESS! Published Daily Calendar Reel Post ID:', pubRes.id);

      // Get permalink
      const permalinkUrl = `https://graph.instagram.com/v20.0/${pubRes.id}?fields=id,permalink,media_type,timestamp&access_token=${token}`;
      const finalRes = await req(permalinkUrl);
      console.log('LIVE REEL DETAILS:', JSON.stringify(finalRes));
      console.log('LIVE URL:', finalRes.permalink);
      return finalRes;
    }

    if (statusRes.status_code === 'ERROR') {
      console.error('Reel processing failed:', statusRes);
      return null;
    }
  }
}

module.exports = { publishDynamicCalendarReel, buildDynamicCaption };

if (require.main === module) {
  const targetDate = process.argv[2] || getISTDateString();
  const videoUrl = `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_calendar_reel_today.mp4`;

  publishDynamicCalendarReel(targetDate, videoUrl).catch(console.error);
}
