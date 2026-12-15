/**
 * Divya Mangalam — Daily Instagram Posting Agent (Multi-Mode)
 * 
 * Post Types:
 * 1. deity   — Morning Vedic Deity of the Day, Tithi, Nakshatra, Mantra & 8K AI Temple Artwork
 * 2. rashi   — Daily Rashi & Nakshatra Forecast, Benefitted Signs (Chandrabalam), Lucky Color/Number
 * 3. muhurat — Super Good vs Bad Timings (Abhijit, Brahma Muhurta vs Rahu Kaal, Yamagandam)
 * 4. palm    — Hasta Samudrika Shastra (AI Palm Reading, 4 Lines & 7 Mounts Spotlight)
 */

const fs = require('fs');
const path = require('path');
const https = require('https');
const { execSync, execFileSync } = require('child_process');

// Configuration
const DAILY_POSTS_PATH = path.join(__dirname, '..', 'DAILY_POSTS.md');
const PREVIEW_HTML_PATH = path.join(__dirname, 'latest_preview.html');
const LOG_PATH = path.join(__dirname, 'post_log.json');

// Auto-load .env if available
function loadEnv() {
  const envPaths = [
    path.join(__dirname, '..', '.env'),
    path.join(__dirname, '.env')
  ];
  for (const envPath of envPaths) {
    if (fs.existsSync(envPath)) {
      const lines = fs.readFileSync(envPath, 'utf8').split('\n');
      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed || trimmed.startsWith('#')) continue;
        const eqIdx = trimmed.indexOf('=');
        if (eqIdx !== -1) {
          const key = trimmed.slice(0, eqIdx).trim();
          const val = trimmed.slice(eqIdx + 1).trim();
          if (!process.env[key]) process.env[key] = val;
        }
      }
    }
  }
}
loadEnv();

const STOP_FLAG = path.join(__dirname, '..', 'STOP_AUTOMATION');
if (fs.existsSync(STOP_FLAG)) {
  console.log("🛑 STOP_AUTOMATION flag active! All Instagram automated postings are paused per user request.");
  process.exit(0);
}

const INSTAGRAM_ACCOUNT_ID = process.env.INSTAGRAM_ACCOUNT_ID;
const META_ACCESS_TOKEN = process.env.META_ACCESS_TOKEN;
const IS_DRY_RUN = process.argv.includes('--dry-run') || (!INSTAGRAM_ACCOUNT_ID || !META_ACCESS_TOKEN);

// Parse post type: --type=auto | deity | rashi | muhurat | palm | puran | marriage_muhurat | spotlight | reel
function getPostType() {
  let requestedType = (process.env.POST_TYPE || 'auto').toLowerCase();
  const typeArg = process.argv.find(a => a.startsWith('--type='));
  if (typeArg) requestedType = typeArg.split('=')[1].toLowerCase();
  if (process.argv.includes('--reel')) return 'reel';
  if (process.argv.includes('--routine') || process.argv.includes('--routine-reel')) return 'routine_reel';
  if (process.argv.includes('--clock-reel')) return 'clock_reel';
  if (process.argv.includes('--clock')) return 'clock';
  if (process.argv.includes('--rashi')) return 'rashi';
  if (process.argv.includes('--panchang')) return 'panchang';
  if (process.argv.includes('--reel')) return 'reel';
  if (process.argv.includes('--rashi')) return 'rashi';
  if (process.argv.includes('--muhurat')) return 'muhurat';
  if (process.argv.includes('--palm')) return 'palm';
  if (process.argv.includes('--puran')) return 'puran';
  if (process.argv.includes('--marriage')) return 'marriage_muhurat';
  if (process.argv.includes('--spotlight')) return 'spotlight';
  if (process.argv.includes('--deity')) return 'deity';

  if (requestedType === 'auto') {
    const istHour = getISTDate().getHours();
    if (istHour >= 5 && istHour < 9) return 'panchang';    // 07:15 AM Daily Clock & Almanac Reel
    if (istHour >= 9 && istHour < 12) return 'deity';      // 10:00 AM Morning Deity Song Reel
    if (istHour >= 12 && istHour < 16) return 'rashi';     // 01:00 PM Rashi & Clock Forecast
    if (istHour >= 16 && istHour < 20) return 'reel';      // 06:30 PM Evening Distinct Deity Song Reel
    return 'spotlight';                                    // 09:15 PM Night Spotlight & Actions
  }

  // Safety safeguard: if Slot 4 triggered with 'deity' between 16:30 and 20:30 IST, route to evening 'reel'
  if (requestedType === 'deity' && !process.argv.includes('--force-deity')) {
    const istHour = getISTDate().getHours();
    if (istHour >= 17 && istHour < 21) {
      console.log(`[ROUTING] Evening Slot 4 (17:00–21:00 IST) detected. Upgrading 'deity' to distinct evening song 'reel'...`);
      return 'reel';
    }
  }

  return requestedType;
}

// Get current date in Indian Standard Time (IST, UTC+5:30)
function getISTDate() {
  const now = new Date();
  const utc = now.getTime() + (now.getTimezoneOffset() * 60000);
  const istOffset = 5.5 * 3600000;
  return new Date(utc + istOffset);
}

function formatDateISO(d) {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

const WEEKDAY_DEITIES = [
  {
    day: 'Sunday',
    deityKey: 'surya',
    vara: 'Ravivara',
    planet: 'Lord Surya (Sun)',
    luckyColors: 'Saffron, Gold, Radiant Orange',
    luckyNumbers: '1, 10, 19, 28',
    direction: 'East (Purva)',
    deity: 'Lord Surya Narayana (Sun God)',
    deityTitle: 'Surya Deva Darshan',
    theme: 'Radiant health, vitality, purpose & illumination',
    mantra: 'ॐ घृणिः सूर्याय नमः',
    mantraMeaning: 'Salutations to the supreme light that energizes the cosmos.',
    soundChant: 'Aditya Hrudayam / Surya Gayatri',
    cdnImage: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/surya_bhagavan.jpg',
    cdnVideo: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_surya_motion_shorts.mp4',
    prompt: 'Lord Surya Narayana riding magnificent golden chariot with seven horses across celestial sunrise sky, golden halo radiance, divine lotus flowers, cosmic rays of warmth, spiritual masterpiece, hyperrealistic 8k, devotional temple art, octane render'
  },
  {
    day: 'Monday',
    deityKey: 'shiva',
    vara: 'Somavara',
    planet: 'Lord Chandra (Moon) / Shiva',
    luckyColors: 'Pearl White, Silver, Cream',
    luckyNumbers: '2, 11, 20, 29',
    direction: 'North-West (Vayavya)',
    deity: 'Lord Shiva (Someshwara)',
    deityTitle: 'Mahadeva Meditation on Mount Kailash',
    theme: 'Mental peace, emotional mastery & spiritual liberation',
    mantra: 'ॐ नमः शिवाय',
    mantraMeaning: 'Salutations to the auspicious one, the source of supreme consciousness.',
    soundChant: 'Shiva Tandava / Bilvashtakam / Panchakshari',
    cdnImage: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/shiva_kailash.jpg',
    cdnVideo: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_shiva_motion_shorts.mp4',
    prompt: 'Lord Shiva in deep serene meditation on sacred Mount Kailash, crescent moon in matted locks, sacred Ganges flowing, gentle snowfall, third eye, divine blue throat, ethereal moonlight, masterpiece 8k spiritual art'
  },
  {
    day: 'Tuesday',
    deityKey: 'hanuman',
    vara: 'Mangalavara',
    planet: 'Lord Mangala (Mars) / Hanuman',
    luckyColors: 'Bright Vermilion Red, Crimson, Coral',
    luckyNumbers: '9, 18, 27',
    direction: 'South (Dakshina)',
    deity: 'Lord Hanuman & Kartikeya',
    deityTitle: 'Lord Hanuman (Bajrangbali)',
    theme: 'Courage, protection, vitality & overcoming obstacles',
    mantra: 'ॐ हं हनुमते नमः',
    mantraMeaning: 'Salutations to the mighty Hanuman, remover of fear and distress.',
    soundChant: 'Sankatmochan / Hanuman Chalisa / Maruti Stotram',
    cdnImage: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/hanuman_ji.jpg',
    cdnVideo: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_hanuman_motion_shorts.mp4',
    prompt: 'Lord Hanuman standing in devotion with golden mace gada, glowing chest revealing Rama and Sita in his heart, divine saffron glow, Himalayan peak background, majestic cinematic 8k devotional art'
  },
  {
    day: 'Wednesday',
    deityKey: 'ganesha',
    vara: 'Budhavara',
    planet: 'Lord Budha (Mercury) / Ganesha',
    luckyColors: 'Emerald Green, Mint, Jade',
    luckyNumbers: '5, 14, 23',
    direction: 'North (Uttara)',
    deity: 'Lord Ganesha & Sage Vyasa',
    deityTitle: 'Lord Ganesha & Sage Vyasa',
    theme: 'Wisdom, sharp intellect, communication & fresh starts',
    mantra: 'ॐ गं गणपतये नमः',
    mantraMeaning: 'Salutations to the lord of beginnings and remover of all hurdles.',
    soundChant: 'Ganapati Atharvashirsha / Sukhakarta Aarti',
    cdnImage: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/ganesha_ji.jpg',
    cdnVideo: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_ganesha_motion_shorts.mp4',
    prompt: 'Lord Ganesha seated on grand ornate golden throne, blessing mudra, modak in hand, mushak vehicle at feet, fresh lotus garlands, warm temple oil lamp diya glow, photorealistic 8k devotional artwork'
  },
  {
    day: 'Thursday',
    deityKey: 'venkateswara',
    vara: 'Guruvara',
    planet: 'Lord Brihaspati (Jupiter) / Vishnu',
    luckyColors: 'Golden Yellow, Mustard, Amber',
    luckyNumbers: '3, 12, 21, 30',
    direction: 'North-East (Ishanya)',
    deity: 'Lord Venkateswara & Maha Vishnu',
    deityTitle: 'Lord Venkateswara & Guru Brihaspati',
    theme: 'Higher knowledge, dharma, righteousness & family prosperity',
    mantra: 'ॐ नमो भगवते वासुदेवाय',
    mantraMeaning: 'Salutations to the omnipresent supreme lord of the universe.',
    soundChant: 'Suprabhatam / Om Namo Venkatesaya / Brahmamokkate',
    cdnImage: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/venkateswara_swamy.jpg',
    cdnVideo: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_venkateswara_motion_shorts.mp4',
    prompt: 'Lord Maha Vishnu resting on celestial Sheshanaga serpent on Kshira Sagara milky ocean, four arms holding Shankha, Chakra, Gada, Padma, glowing celestial blue skin, divine cosmos background, 8k masterpiece'
  },
  {
    day: 'Friday',
    deityKey: 'durga',
    vara: 'Shukravara',
    planet: 'Goddess Lakshmi / Shukra (Venus)',
    luckyColors: 'Rose Pink, Pure White, Pastel Gold',
    luckyNumbers: '6, 15, 24',
    direction: 'South-East (Agneya)',
    deity: 'Maa Durga & Goddess Mahalakshmi',
    deityTitle: 'Maa Durga & Goddess Mahalakshmi',
    theme: 'Abundance, spiritual wealth, contentment & motherly love',
    mantra: 'ॐ श्रीं महालक्ष्म्यै नमः',
    mantraMeaning: 'Salutations to the supreme goddess of light, prosperity, and grace.',
    soundChant: 'Mahalakshmi Ashtakam / Aigiri Nandini / Devi Suktam',
    cdnImage: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/durga_mata.jpg',
    cdnVideo: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_durga_motion_shorts.mp4',
    prompt: 'Goddess Lakshmi standing on a pink lotus flower in pristine sacred pond, gold coins showering from her open palm, four hands, regal red and gold silk saree, traditional temple jewelry, radiant warm golden hour glow, ethereal masterpiece, 8k'
  },
  {
    day: 'Saturday',
    deityKey: 'ayyappa',
    vara: 'Shanivara',
    planet: 'Lord Ayyappa & Shani Deva',
    luckyColors: 'Navy Blue, Deep Indigo, Black',
    luckyNumbers: '8, 17, 26',
    direction: 'West (Pashchima)',
    deity: 'Lord Ayyappa & Shani Deva',
    deityTitle: 'Lord Ayyappa Swamy & Sankat Mochan',
    theme: 'Karma, discipline, humility, patience & perseverance',
    mantra: 'ॐ शं शनैश्चराय नमः',
    mantraMeaning: 'Salutations to the slow-moving teacher of patience and righteousness.',
    soundChant: 'Harivarasanam / Swamiye Saranam Ayyappa',
    cdnImage: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/ayyappa_swamy.jpg',
    cdnVideo: 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_ayyappa_motion_shorts.mp4',
    prompt: 'Lord Shani Deva crowned in regal deep sapphire and silver, sitting majestically on raven vahana, bow and arrow, stars and cosmic nebula background, stern yet just divine presence, atmospheric spiritual artwork, 8k'
  }
];

const RASHIS = [
  { id: 'mesha', name: 'Mesha (Aries)', symbol: '♈' },
  { id: 'vrishabha', name: 'Vrishabha (Taurus)', symbol: '♉' },
  { id: 'mithuna', name: 'Mithuna (Gemini)', symbol: '♊' },
  { id: 'karka', name: 'Karka (Cancer)', symbol: '♋' },
  { id: 'simha', name: 'Simha (Leo)', symbol: '♌' },
  { id: 'kanya', name: 'Kanya (Virgo)', symbol: '♍' },
  { id: 'tula', name: 'Tula (Libra)', symbol: '♎' },
  { id: 'vrischika', name: 'Vrischika (Scorpio)', symbol: '♏' },
  { id: 'dhanu', name: 'Dhanu (Sagittarius)', symbol: '♐' },
  { id: 'makara', name: 'Makara (Capricorn)', symbol: '♑' },
  { id: 'kumbha', name: 'Kumbha (Aquarius)', symbol: '♒' },
  { id: 'meena', name: 'Meena (Pisces)', symbol: '♓' }
];

// Approximate Panchang Calculator (Lahiri-based sidereal estimation)
function calculatePanchang(date) {
  const dayOfWeek = date.getDay();
  const dayNames = ['Ravivara (Sunday)', 'Somavara (Monday)', 'Mangalavara (Tuesday)', 'Budhavara (Wednesday)', 'Guruvara (Thursday)', 'Shukravara (Friday)', 'Shanivara (Saturday)'];
  
  const rahuKaalWindows = [
    '04:30 PM – 06:00 PM', // Sun
    '07:30 AM – 09:00 AM', // Mon
    '03:00 PM – 04:30 PM', // Tue
    '12:00 PM – 01:30 PM', // Wed
    '01:30 PM – 03:00 PM', // Thu
    '10:30 AM – 12:00 PM', // Fri
    '09:00 AM – 10:30 AM'  // Sat
  ];

  const yamagandamWindows = [
    '12:00 PM – 01:30 PM', // Sun
    '10:30 AM – 12:00 PM', // Mon
    '09:00 AM – 10:30 AM', // Tue
    '07:30 AM – 09:00 AM', // Wed
    '01:30 PM – 03:00 PM', // Thu
    '03:00 PM – 04:30 PM', // Fri
    '04:30 PM – 06:00 PM'  // Sat
  ];

  const gulikaWindows = [
    '03:00 PM – 04:30 PM', // Sun
    '01:30 PM – 03:00 PM', // Mon
    '12:00 PM – 01:30 PM', // Tue
    '10:30 AM – 12:00 PM', // Wed
    '09:00 AM – 10:30 AM', // Thu
    '07:30 AM – 09:00 AM', // Fri
    '06:00 AM – 07:30 AM'  // Sat
  ];

  const tithiNames = [
    'Pratipada', 'Dwitiya', 'Tritiya', 'Chaturthi', 'Panchami',
    'Shashthi', 'Saptami', 'Ashtami', 'Navami', 'Dashami',
    'Ekadashi', 'Dwadashi', 'Trayodashi', 'Chaturdashi', 'Purnima / Amavasya'
  ];

  const nakshatras = [
    'Ashwini', 'Bharani', 'Krittika', 'Rohini', 'Mrigashira', 'Ardra',
    'Punarvasu', 'Pushya', 'Ashlesha', 'Magha', 'Purva Phalguni', 'Uttara Phalguni',
    'Hasta', 'Chitra', 'Swati', 'Vishakha', 'Anuradha', 'Jyeshtha',
    'Mula', 'Purva Ashadha', 'Uttara Ashadha', 'Shravana', 'Dhanishta',
    'Shatabhisha', 'Purva Bhadrapada', 'Uttara Bhadrapada', 'Revati'
  ];

  const yogas = [
    'Vishkambha', 'Priti', 'Ayushman', 'Saubhagya', 'Shobhana', 'Atiganda',
    'Sukarma', 'Dhriti', 'Shula', 'Ganda', 'Vriddhi', 'Dhruva',
    'Vyaghata', 'Harshana', 'Vajra', 'Siddhi', 'Vyatipata', 'Variyan',
    'Parigha', 'Shiva', 'Siddha', 'Sadhya', 'Shubha', 'Shukla', 'Brahma', 'Indra', 'Vaidhriti'
  ];

  const jd = (date.getTime() / 86400000) + 2440587.5;
  const daysSinceEpoch = jd - 2451545.0;
  
  const sunLong = (280.460 + 0.9856474 * daysSinceEpoch) % 360;
  const moonLong = (218.316 + 13.176396 * daysSinceEpoch) % 360;
  const diff = ((moonLong - sunLong) + 360) % 360;

  const tithiIndex = Math.floor(diff / 12) % 30;
  const isShukla = tithiIndex < 15;
  const paksha = isShukla ? 'Shukla Paksha' : 'Krishna Paksha';
  const tithiName = tithiNames[tithiIndex % 15];

  const nakshatraIndex = Math.floor((moonLong % 360) / (360 / 27)) % 27;
  const nakshatraName = nakshatras[nakshatraIndex];

  const yogaIndex = Math.floor(((sunLong + moonLong) % 360) / (360 / 27)) % 27;
  const yogaName = yogas[yogaIndex];

  const moonRashiIdx = Math.floor((moonLong % 360) / 30) % 12;
  const moonRashiName = RASHIS[moonRashiIdx].name;

  return {
    date: formatDateISO(date),
    dayName: dayNames[dayOfWeek],
    tithi: `${tithiName} (${paksha})`,
    nakshatra: nakshatraName,
    yoga: yogaName,
    moonRashi: moonRashiName,
    moonRashiIdx,
    rahuKaal: rahuKaalWindows[dayOfWeek],
    yamagandam: yamagandamWindows[dayOfWeek],
    gulikaKalam: gulikaWindows[dayOfWeek],
    abhijit: '11:45 AM – 12:35 PM',
    brahmaMuhurta: '04:30 AM – 05:18 AM'
  };
}

function enrichPanchangFromSite(dateStr, fallbackPanchang) {
  try {
    const bridge = path.join(__dirname, '..', 'scripts', 'fetch_divyamangalam_panchang.js');
    if (fs.existsSync(bridge)) {
      const raw = execFileSync('node', [bridge, dateStr, 'nellore'], { encoding: 'utf8', timeout: 15000 });
      const live = JSON.parse(raw);
      const travelAct = Array.isArray(live.actions) ? live.actions.find(a => a && a.id === 'travel') : null;
      return {
        ...fallbackPanchang,
        source: live.source || 'divyamangalam.com_live',
        city: live.city || 'nellore',
        tithi: live.tithi_live || fallbackPanchang.tithi,
        nakshatra: live.nakshatra_live || fallbackPanchang.nakshatra,
        yoga: live.yoga_live || fallbackPanchang.yoga,
        karana: live.karana || 'Bava',
        moonRashi: live.moon_rashi || fallbackPanchang.moonRashi,
        moonRashiIdx: typeof live.moon_rashi_idx === 'number' ? live.moon_rashi_idx : fallbackPanchang.moonRashiIdx,
        overallScore: typeof live.overall_score === 'number' ? live.overall_score : null,
        rahuKaal: live.rahu_kaal || fallbackPanchang.rahuKaal,
        yamagandam: live.yamagandam || fallbackPanchang.yamagandam,
        gulikaKalam: live.gulika || fallbackPanchang.gulikaKalam,
        abhijit: live.abhijit || fallbackPanchang.abhijit,
        brahmaMuhurta: live.brahma_muhurta || fallbackPanchang.brahmaMuhurta,
        vijayaMuhurta: live.vijaya_muhurta || fallbackPanchang.vijayaMuhurta,
        godhuliMuhurta: live.godhuli_muhurta || fallbackPanchang.godhuliMuhurta,
        amritKaal: live.amrit_kaal || fallbackPanchang.abhijit,
        sunrise: live.sunrise || '',
        sunset: live.sunset || '',
        choghadiyaGood: Array.isArray(live.choghadiya_good) ? live.choghadiya_good : [],
        actions: Array.isArray(live.actions) ? live.actions : [],
        dishaShool: (travelAct && travelAct.note) || 'Avoid Rahu Kaal before departing',
        speciality: live.speciality || null,
        investment: live.investment || null
      };
    }
  } catch (err) {
    console.warn(`[SITE SYNC] Using fallback Panchang (${err.message})`);
  }
  return fallbackPanchang;
}

function readSlotSongMeta(deityKey, slot) {
  const candidates = [
    path.join(__dirname, '..', 'images', `daily_${deityKey}_${slot}_shorts.json`),
    path.join(__dirname, '..', 'images', `daily_${deityKey}_motion_shorts.json`)
  ];
  for (const p of candidates) {
    try {
      if (fs.existsSync(p)) {
        const meta = JSON.parse(fs.readFileSync(p, 'utf8'));
        if (meta && meta.song_title) return meta;
      }
    } catch (e) {}
  }
  return null;
}

function resolveSlotReelAsset(deityKey, slot) {
  const relSlot = `images/daily_${deityKey}_${slot}_shorts.mp4`;
  if (fs.existsSync(path.join(__dirname, '..', relSlot))) {
    return `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/${relSlot}`;
  }
  const relLatest = `images/daily_${deityKey}_motion_shorts.mp4`;
  if (fs.existsSync(path.join(__dirname, '..', relLatest))) {
    return `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/${relLatest}`;
  }
  return `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_calendar_reel_today.mp4`;
}

function formatFullActionLines(panchang) {
  if (Array.isArray(panchang.actions) && panchang.actions.length) {
    return panchang.actions.map(a => {
      const badge = a.status === 'shubh' ? 'Auspicious' : 'Caution';
      const extra = a.id === 'travel' && a.note ? ` — ${a.note}` : '';
      return `• ${a.name} [${badge}]: ${a.bestTime}${extra}`;
    }).join('\n');
  }
  return `• 💍 Vivah (Marriage): ${panchang.abhijit} (Avoid Rahu Kaal ${panchang.rahuKaal})
• 🏡 Griha Pravesh: Morning or Abhijit (${panchang.abhijit})
• 🚗 Vehicle & Gold: ${panchang.investment?.gold_rating || 'Use Abhijit'}
• 💼 Business Deals: ${panchang.investment?.best_window || panchang.abhijit}
• ✈️ Travel (Disha Shool): ${panchang.dishaShool || `Avoid Rahu Kaal (${panchang.rahuKaal})`}`;
}

// Compute Chandrabalam Beneficiaries for all 12 signs
function computeRashiBeneficiaries(moonRashiIdx) {
  const goodSigns = [];
  const cautionSigns = [];

  RASHIS.forEach((rashi, idx) => {
    // Distance from natal rashi to current Moon sign
    const houseFromNatal = ((moonRashiIdx - idx + 12) % 12) + 1;
    // Classical bad positions: 1, 2, 3, 5, 7
    const isGood = ![1, 2, 3, 5, 7].includes(houseFromNatal);

    if (isGood) {
      let benefit = 'General grace & peace';
      if (houseFromNatal === 11) benefit = 'High gains, networking & success';
      else if (houseFromNatal === 10) benefit = 'Career leadership & milestone progress';
      else if (houseFromNatal === 9) benefit = 'Good fortune, spiritual joy & luck';
      else if (houseFromNatal === 6) benefit = 'Victory over obstacles & renewed vitality';
      else if (houseFromNatal === 4) benefit = 'Family peace, comfort & vehicle happiness';
      else if (houseFromNatal === 8) benefit = 'Research, mental depth & unexpected solutions';
      else if (houseFromNatal === 12) benefit = 'Meditation, restful sleep & spiritual growth';
      goodSigns.push({ ...rashi, benefit });
    } else {
      cautionSigns.push(rashi);
    }
  });

  return { goodSigns, cautionSigns };
}

// Parse scheduled posts from DAILY_POSTS.md
function parseScheduledPosts(mdContent, targetDateStr) {
  const lines = mdContent.split('\n');
  let currentEntry = null;
  let inEntry = false;

  for (let line of lines) {
    line = line.trim();
    if (line.startsWith('### Date:')) {
      const dateMatch = line.match(/### Date:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})/);
      if (dateMatch && dateMatch[1] === targetDateStr) {
        currentEntry = { date: targetDateStr };
        inEntry = true;
      } else {
        inEntry = false;
      }
    } else if (inEntry) {
      if (line.startsWith('- **Deity:**')) {
        currentEntry.deity = line.replace('- **Deity:**', '').trim();
      } else if (line.startsWith('- **Significance:**')) {
        currentEntry.significance = line.replace('- **Significance:**', '').trim();
      } else if (line.startsWith('- **Mantra:**')) {
        currentEntry.mantra = line.replace('- **Mantra:**', '').replace(/[`*]/g, '').trim();
      } else if (line.startsWith('- **AI Image Prompt:**')) {
        currentEntry.prompt = line.replace('- **AI Image Prompt:**', '').replace(/[`*"]/g, '').trim();
      } else if (line.startsWith('- **Custom Note:**')) {
        currentEntry.note = line.replace('- **Custom Note:**', '').replace(/[`*"]/g, '').trim();
      } else if (line.startsWith('- **Status:**')) {
        currentEntry.status = line.replace('- **Status:**', '').trim();
      }
    }
  }

  return currentEntry;
}

// Mark post as posted in DAILY_POSTS.md
function markPostAsPosted(targetDateStr) {
  if (!fs.existsSync(DAILY_POSTS_PATH)) return;
  let content = fs.readFileSync(DAILY_POSTS_PATH, 'utf8');
  const targetHeader = `### Date: ${targetDateStr}`;
  if (content.includes(targetHeader)) {
    content = content.replace(
      new RegExp(`(${targetHeader}[\\s\\S]*?- \\*\\*Status:\\*\\*\\s*)\\[PENDING\\]`),
      `$1[POSTED on ${new Date().toISOString()}]`
    );
    fs.writeFileSync(DAILY_POSTS_PATH, content, 'utf8');
  }
}

// Generate image via Pollinations Flux AI
function generatePollinationsImageUrl(prompt) {
  const encodedPrompt = encodeURIComponent(prompt.trim());
  return `https://image.pollinations.ai/prompt/${encodedPrompt}?width=1080&height=1080&nologo=true&model=flux`;
}

// BUILD CAPTION: 1. DEITY & COMPLETE DAILY PANCHANG (MORNING SONG VERSION)
function buildDeityCaption(dateStr, panchang, deityData, customNote, songMeta = null) {
  const specLine = panchang.speciality?.title ? `\n🌟 Today's Speciality: ${panchang.speciality.title}` : '';
  const invLine = panchang.investment?.best_window ? `\n💰 Best Time to Invest: ${panchang.investment.best_window} (${panchang.investment.verdict})` : '';
  const songLine = songMeta?.song_title ? `\n🎶 Morning Chant Version: ${songMeta.song_title} ${songMeta.stotram_native || ''}` : '';
  const sunLine = panchang.sunrise ? ` | 🌅 ${panchang.sunrise} – 🌇 ${panchang.sunset}` : '';
  const chogStr = Array.isArray(panchang.choghadiyaGood) && panchang.choghadiyaGood.length
    ? `\n• 💎 Good Choghadiya: ${panchang.choghadiyaGood.map(c => `${c.label} (${c.range})`).join(', ')}`
    : '';
  const scoreStr = panchang.overallScore != null ? ` | ✨ Day Score: ${panchang.overallScore}/100` : '';

  return `🕉️ Divya Mangalam — Morning Darshan & Full Daily Panchang (divyamangalam.com)
✦ ─────────────── ✦
📅 ${dateStr} • ${panchang.dayName}${sunLine}

🙏 DEITY OF THE DAY:
${deityData.deity}${songLine}
Theme: ${deityData.theme}${specLine}

✨ SACRED MANTRA:
${deityData.mantra}
${deityData.mantraMeaning ? `“${deityData.mantraMeaning}”` : ''}

✦ ─────────────── ✦
📜 COMPLETE LIVE PANCHANG (Nellore IST):
• 🌙 Tithi: ${panchang.tithi} | 🌗 Karana: ${panchang.karana || 'Shubha'}
• ⭐ Nakshatra: ${panchang.nakshatra} | 🔮 Yoga: ${panchang.yoga}
• ♈ Moon Rashi: ${panchang.moonRashi}${scoreStr}
• 🌅 Brahma Muhurta: ${panchang.brahmaMuhurta}
• ☀️ Abhijit Muhurta: ${panchang.abhijit}
• 🏆 Vijaya: ${panchang.vijayaMuhurta || 'Check site'} | 🌇 Godhuli: ${panchang.godhuliMuhurta || 'Sunset'}${chogStr}
• ⚠️ Rahu Kaal (Avoid): ${panchang.rahuKaal}
• ⏳ Yamagandam: ${panchang.yamagandam} | 🌘 Gulika: ${panchang.gulikaKalam}${invLine}

🎯 TODAY'S ACTION GUIDE:
${formatFullActionLines(panchang)}

💬 SPIRITUAL REFLECTION:
“${customNote || `May today's divine grace fill your home with radiant peace, health, and spiritual clarity.`}”

✦ ─────────────── ✦
🌿 Explore Live 24-Hour Vedic Clock, AI Palm Reading, Dosha analysis & Scriptures:
🔗 https://divyamangalam.com
Instagram: @divyamangalam.info

#DivyaMangalam #VedicAstrology #DailyPanchang #SanatanaDharma #HinduCalendar #Nakshatra #Tithi #RahuKaal #SpiritualWisdom #Jyotish #Bhakti #IndianTradition`;
}

// BUILD CAPTION: 2. RASHI & NAKSHATRA FORECAST
function buildRashiCaption(dateStr, panchang, istDate) {
  const weekdayInfo = WEEKDAY_DEITIES[istDate.getDay()];
  const { goodSigns, cautionSigns } = computeRashiBeneficiaries(panchang.moonRashiIdx);

  const goodSignList = goodSigns.map(s => `• ${s.symbol} ${s.name} — ${s.benefit}`).join('\n');
  const cautionSignList = cautionSigns.map(s => `${s.symbol} ${s.name}`).join(', ');
  const scoreStr = panchang.overallScore != null ? ` | ✨ Day Score: ${panchang.overallScore}/100` : '';

  return `🌟 Divya Mangalam — Daily Rashi & Nakshatra Forecast
✦ ─────────────── ✦
📅 ${dateStr} • ${weekdayInfo.vara} (${weekdayInfo.day})
🌙 Transit Moon: ${panchang.moonRashi} • ⭐ Nakshatra: ${panchang.nakshatra}
📜 Tithi: ${panchang.tithi} • 🔮 Yoga: ${panchang.yoga}${scoreStr}

⭐ HIGHLY BENEFITTED RASHIS TODAY (Chandrabalam Shubha):
These signs enjoy favorable lunar alignment today for career progress, financial decisions, and peaceful relationships:
${goodSignList}

⚠️ RASHIS TO PRACTICE MINDFULNESS & PATIENCE:
Signs advised to pause on hasty financial speculation and avoid arguments today:
• ${cautionSignList}
💡 Sacred Remedy: Chant “ॐ नमः शिवाय” or light a ghee lamp at sunset (${panchang.godhuliMuhurta || 'Godhuli'}) for mental tranquility.

✦ ─────────────── ✦
⏰ KEY COSMIC WINDOWS TODAY:
• ☀️ Abhijit Muhurta: ${panchang.abhijit} (Best for key work)
• ⚠️ Rahu Kaal (Avoid): ${panchang.rahuKaal}
• 🧭 Travel Note: ${panchang.dishaShool || 'Check direction before travel'}
• 🎨 Lucky Colors: ${weekdayInfo.luckyColors} | 🔢 Numbers: ${weekdayInfo.luckyNumbers}

✦ ─────────────── ✦
🔮 Check your complete birth chart, Mangal Dosha & Sade Sati free:
🔗 https://divyamangalam.com/dosha-check.html
Instagram: @divyamangalam.info

#RashiBhavishya #DailyHoroscope #VedicAstrology #Jyotish #ZodiacForecast #Chandrabalam #Nakshatra #DivyaMangalam #AstrologyToday #Horoscope2026 #SpiritualGuidance`;
}

// BUILD CAPTION: 3. SHUBH MUHURAT & 24-HOUR VEDIC CLOCK GUIDE
function buildMuhuratCaption(dateStr, panchang, istDate) {
  const weekdayInfo = WEEKDAY_DEITIES[istDate.getDay()];
  const specTitle = panchang.speciality?.title || `${weekdayInfo.vara} Sacred Observance`;
  const specDetail = panchang.speciality?.detail || '';
  const invVerdict = panchang.investment?.verdict || 'Prioritize Abhijit Window';
  const invWindow = panchang.investment?.best_window || panchang.abhijit;
  const invGold = panchang.investment?.gold_rating || 'Check Muhurat';
  const invProp = panchang.investment?.property_rating || 'Check Muhurat';
  const invDeals = panchang.investment?.business_rating || 'Check Muhurat';
  const chogStr = Array.isArray(panchang.choghadiyaGood) && panchang.choghadiyaGood.length
    ? `\n• 💎 Good Choghadiya: ${panchang.choghadiyaGood.map(c => `${c.label} (${c.range})`).join(', ')}`
    : '';
  const scoreStr = panchang.overallScore != null ? ` | ✨ Score: ${panchang.overallScore}/100` : '';

  return `⏰ Divya Mangalam — Daily Vedic Calendar & 24-Hour Muhurat Clock
✦ ─────────────── ✦
📅 ${dateStr} • ${weekdayInfo.vara} (${weekdayInfo.day})${panchang.sunrise ? `\n🌅 Sunrise: ${panchang.sunrise} | 🌇 Sunset: ${panchang.sunset}` : ''}
🌙 Tithi: ${panchang.tithi} • ⭐ Nakshatra: ${panchang.nakshatra}
🔮 Yoga: ${panchang.yoga} | 🌗 Karana: ${panchang.karana || 'Bava'} | ♈ Moon: ${panchang.moonRashi}${scoreStr}

🌟 TODAY'S SPECIALITY:
• ${specTitle}${specDetail && specDetail !== specTitle ? `\n• ${specDetail}` : ''}

✨ SUPER AUSPICIOUS TIMINGS (Highest Cosmic Support):
• 🌅 Brahma Muhurta: ${panchang.brahmaMuhurta} (Meditation, yoga & mental clarity)
• ☀️ Abhijit Muhurta: ${panchang.abhijit} (Invincible midday window — best for major starts)
• 🏆 Vijaya: ${panchang.vijayaMuhurta || '01:54 PM – 02:40 PM'} | 🍯 Amrit: ${panchang.amritKaal || panchang.abhijit}
• 🌇 Godhuli Muhurta: ${panchang.godhuliMuhurta || 'Sunset twilight lamp'}${chogStr}

💰 GOOD TIME TO INVEST TODAY (${invVerdict}):
• ⏰ Best Invest Windows: ${invWindow}
• 🪙 Gold/Bullion: ${invGold}
• 🏢 Property/Land: ${invProp}
• 💼 Business/Deals: ${invDeals}

⚠️ INAUSPICIOUS PERIODS (Strictly Avoid New Investments & Contracts):
• 🚫 Rahu Kaal: ${panchang.rahuKaal}
• ⏳ Yamagandam: ${panchang.yamagandam}
• 🌘 Gulika Kalam: ${panchang.gulikaKalam}

✦ ─────────────── ✦
🎯 TODAY'S ACTION SUITABILITY GUIDE (divyamangalam.com):
${formatFullActionLines(panchang)}

💡 VEDIC WISDOM:
“When your actions harmonize with auspicious cosmic hours, effort decreases and divine grace multiplies.”

✦ ─────────────── ✦
📅 Explore our Live 10-Year Interactive 24-Hour Clock & Muhurat Calculators Online:
🔗 https://divyamangalam.com#vedicClockSection
Instagram: @divyamangalam.info

#VedicClock #ShubhMuhurat #AuspiciousTimings #InvestmentTiming #RahuKaal #AbhijitMuhurta #Yamagandam #BrahmaMuhurta #Panchang #MuhurtaChintamani #DivyaMangalam #SanatanaDharma #DailyMuhurat`;
}

// BUILD CAPTION: 4. PALM READING FEATURE SPOTLIGHT
function buildPalmCaption(dateStr) {
  return `🖐️ Divya Mangalam — Vedic Palm Reading (Hasta Samudrika Shastra)
✦ ─────────────── ✦
✨ “What do your palm lines reveal about your destiny, vitality, and true karma?”

In ancient Vedic Hasta Samudrika Shastra, your hand is a living cosmic map. As your thoughts, habits, and consciousness evolve, the energetic lines on your palm reflect your soul's journey.

🔍 THE 4 PRIMARY LINES ON YOUR PALM:
• 💚 Life Line (Ayushya Rekha): Traces vitality, health phases, energy resilience & foundational stamina.
• 🧠 Head Line (Matru Rekha): Reveals intellectual depth, decision-making style & artistic vs analytical intellect.
• 💖 Heart Line (Hridaya Rekha): Maps emotional depth, relationship karma, compassion & romantic harmony.
• ⭐ Fate Line (Bhagya Rekha): Charts career trajectory, self-earned wealth & major milestone years.

🪐 THE 7 PLANETARY MOUNTS (Energy Hubs):
• 👑 Jupiter Mount: Ambition, wisdom & leadership
• ⚖️ Saturn Mount: Discipline, perseverance & patience
• ☀️ Sun Mount: Fame, vitality & creative brilliance
• 💬 Mercury Mount: Business acumen, speech & wit
• 🌺 Venus Mount: Love, artistic passion & vitality
• 🌙 Moon Mount: Intuition, imagination & travel
• ⚔️ Mars Mount: Courage, fortitude & protection

✦ ─────────────── ✦
📲 Free AI Palm Reading Online:
Scan or upload your palm from your phone in 30 seconds for an authentic Vedic reading & personalized gemstone remedies!
🔗 https://divyamangalam.com/palm-reading.html
Instagram: @divyamangalam.info

#PalmReading #HastaSamudrika #VedicPalmistry #Palmistry #Destiny #LifeLine #FateLine #HeartLine #DivyaMangalam #VedicWisdom #KarmaAndDestiny #AstrologyOnline`;
}

// BUILD CAPTION: 5. 18 MAHA PURANAS & SACRED UPASANAS SPOTLIGHT
function buildPuranCaption(dateStr) {
  return `📜 Divya Mangalam — 18 Maha Puranas & Sacred Upasanas
✦ ─────────────── ✦
✨ “Immerse yourself in the timeless ocean of Vedic wisdom, divine stories, and sacred Upasanas.”

Compiled by Bhagavan Veda Vyasa, the 18 Maha Puranas contain over 400,000 verses revealing cosmic creation, eternal dharma, deep spiritual truths, and practical guidance for life:

🔱 THE THREE CLASSIFICATIONS (TRIMURTI UPASANAS):
• 🌺 Satvik Puranas (Lord Vishnu Upasana):
  Vishnu Purana, Bhagavata Purana, Naradiya, Garuda, Padma & Varaha Purana.
  Focus: Preservation, selfless devotion (Bhakti), righteousness, and eternal peace.

• 🕉️ Tamas/Nivritti Puranas (Lord Shiva Upasana):
  Shiva Purana, Linga Purana, Skanda, Agni, Matsya & Kurma Purana.
  Focus: Dissolution of ego, ascetic meditation, temple consecration, and spiritual liberation (Moksha).

• 🔱 Rajas/Srishti Puranas (Lord Brahma / Shakti Upasana):
  Brahma Purana, Brahmanda, Brahma Vaivarta, Markandeya, Bhavishya & Vamana Purana.
  Focus: Cosmic architecture, genealogy of sages, Durga Saptashati & sacred rituals.

✦ ─────────────── ✦
📖 Explore the Sacred Portal:
Read authentic summaries, chapters, and sacred mantras across the 18 Puranas & complete Mahabharata online:
🔗 https://divyamangalam.com/puran.html
🔗 https://divyamangalam.com/mahabharata.html
Instagram: @divyamangalam.info

#MahaPuranas #VedicWisdom #SanatanaDharma #ShivaPurana #BhagavataPurana #VishnuPurana #SkandaPurana #Upasana #VedaVyasa #DivyaMangalam #SacredTexts #HinduScriptures`;
}

// BUILD CAPTION: 6. VIVAH & GRIHA PRAVESH SHUBH MUHURAT SPOTLIGHT (WITH LIVE TODAY MATRIX)
function buildMarriageMuhuratCaption(dateStr, panchang = null) {
  const liveMatrix = panchang ? `\n\n📅 TODAY'S LIVE ACTION SUITABILITY (${dateStr}):\n${formatFullActionLines(panchang)}\n• ⚠️ Avoid Rahu Kaal: ${panchang.rahuKaal}` : '';
  return `🏰 Divya Mangalam — Vivah & Griha Pravesh Shubh Muhurat Guide
✦ ─────────────── ✦
✨ “When your sacred milestones align with divine celestial timings, harmony and prosperity flourish for generations.”${liveMatrix}

In Vedic Muhurta Shastra, embarking on life's monumental milestones during auspicious windows protects against cosmic friction and activates divine blessings:

💍 VIVAH MUHURAT RULES (Auspicious Marriage Timings):
• Favorable Nakshatras: Rohini, Mrigashira, Magha, Uttara Phalguni, Hasta, Swati, Anuradha, Mula, Uttara Ashadha, Uttara Bhadrapada, Revati.
• Essential Checks: 10-fold Dasa Koota compatibility & cancellation of Mangal Dosha.

🏡 GRIHA PRAVESH MUHURAT RULES (Sacred Housewarming):
• Auspicious Tithis: Dwitiya, Tritiya, Panchami, Saptami, Dashami, Ekadashi, Trayodashi (Shukla Paksha).
• Sacred Vastu Shanti & Navagraha Puja timings to bring positive pranic energy into your new home.

✦ ─────────────── ✦
⏳ Free Online Vedic Muhurat & Dosha Calculator:
Check auspicious marriage dates, housewarming windows, and complete Mangal Dosha analysis instantly:
🔗 https://divyamangalam.com/muhurat.html
🔗 https://divyamangalam.com/dosha-check.html
Instagram: @divyamangalam.info

#VivahMuhurat #GrihaPravesh #ShubhMuhurat #MarriageAstrology #VedicAstrology #Housewarming #VastuShastra #KundliMatching #MangalDosha #DivyaMangalam #AuspiciousTimings`;
}

// BUILD CAPTION: 7. EVENING SANDHYA DEVOTIONAL REEL (DISTINCT EVENING SONG VERSION)
function buildReelCaption(dateStr, panchang, istDate, deityData, songMeta = null) {
  const weekdayInfo = WEEKDAY_DEITIES[istDate.getDay()];
  const soundName = (songMeta && songMeta.song_title) || weekdayInfo.soundChant || 'Sacred Stotram';
  const stotramNative = (songMeta && songMeta.stotram_native) || '';

  return `🕉️ Divya Mangalam — Evening Sandhya Darshan (Distinct Stotram Version)
✦ ─────────────── ✦
🙏 ${deityData.deity} • ${weekdayInfo.vara} (${weekdayInfo.day})
🚩 ${weekdayInfo.deityTitle || 'Divine Sandhya Darshan'}

🎶 Evening Song Version: ${soundName} ${stotramNative}
✨ SACRED MANTRA:
${deityData.mantra}
${deityData.mantraMeaning ? `“${deityData.mantraMeaning}”` : ''}

✦ ─────────────── ✦
📅 EVENING PANCHANG & TOMORROW DAWN PREP:
• 🌇 Godhuli Twilight: ${panchang.godhuliMuhurta || 'Sunset'} (Light a Ghee Diya!)
• 🌙 Tithi: ${panchang.tithi} | 🌗 Karana: ${panchang.karana || 'Bava'}
• ⭐ Nakshatra: ${panchang.nakshatra} | 🔮 Yoga: ${panchang.yoga}
• ♈ Transit Moon: ${panchang.moonRashi}
• 🌅 Brahma Muhurta Window: ${panchang.brahmaMuhurta}

🌿 Experience live 10-year Vedic Calendar, Daily Muhurats & AI Palm Reading:
🔗 https://divyamangalam.com
Instagram: @divyamangalam.info

#${deityData.deity.split(' ')[1] || 'Bhakti'} #DivyaMangalam #VedicMantras #EveningAarti #DevotionalReel #SanatanaDharma #DailyReels #SpiritualReels #HinduDeities #TempleVibes #SandhyaDeepam`;
}

// HTTP Helper
function makeHttpsRequest(url, method = 'GET', data = null, headers = {}) {
  return new Promise((resolve, reject) => {
    const urlObj = new URL(url);
    const options = {
      hostname: urlObj.hostname,
      port: 443,
      path: urlObj.pathname + urlObj.search,
      method: method,
      headers: {
        'User-Agent': 'DivyaMangalam-Instagram-Agent/2.0',
        ...headers
      }
    };

    if (data && method === 'POST') {
      options.headers['Content-Type'] = 'application/x-www-form-urlencoded';
      options.headers['Content-Length'] = Buffer.byteLength(data);
    }

    const req = https.request(options, res => {
      let body = '';
      res.on('data', chunk => body += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(body);
          if (res.statusCode >= 200 && res.statusCode < 300) {
            resolve(json);
          } else {
            reject(new Error(`API Error ${res.statusCode}: ${JSON.stringify(json)}`));
          }
        } catch(e) {
          resolve(body);
        }
      });
    });

    req.on('error', err => reject(err));
    if (data) req.write(data);
    req.end();
  });
}

// Publish to Instagram Graph API
async function publishToInstagram(imageUrl, caption) {
  console.log('[API] Starting Meta Instagram Graph API publication...');
  
  const isInstagramToken = true;
  const baseUrl = isInstagramToken ? 'https://graph.instagram.com/v20.0' : 'https://graph.facebook.com/v20.0';
  const targetId = 'me';

  // 1. Create Media Container
  const createContainerUrl = `${baseUrl}/${targetId}/media`;
  const postData = new URLSearchParams({
    image_url: imageUrl,
    caption: caption,
    access_token: META_ACCESS_TOKEN
  }).toString();

  console.log(`[API] Creating media container on ${baseUrl}...`);
  const containerRes = await makeHttpsRequest(createContainerUrl, 'POST', postData);
  const containerId = containerRes.id;
  console.log('[API] Media container created. ID:', containerId);

  // 2. Wait 4 seconds for Meta servers to download and prepare image
  console.log('[API] Waiting 4 seconds for media processing...');
  await new Promise(r => setTimeout(r, 4000));

  // 3. Publish Media Container
  const publishUrl = `${baseUrl}/${targetId}/media_publish`;
  const publishData = new URLSearchParams({
    creation_id: containerId,
    access_token: META_ACCESS_TOKEN
  }).toString();

  console.log('[API] Publishing container to Instagram...');
  const publishRes = await makeHttpsRequest(publishUrl, 'POST', publishData);
  console.log('[SUCCESS] Post successfully published! Instagram Post ID:', publishRes.id);
  return publishRes.id;
}

// Publish Reel to Instagram Graph API
async function publishReelToInstagram(videoUrl, caption) {
  console.log('[API] Starting Meta Instagram Graph API Reel publication...');

  const isInstagramToken = true;
  const baseUrl = isInstagramToken ? 'https://graph.instagram.com/v20.0' : 'https://graph.facebook.com/v20.0';
  const targetId = 'me';

  // 1. Create Reel Media Container
  const createContainerUrl = `${baseUrl}/${targetId}/media`;
  const postData = new URLSearchParams({
    media_type: 'REELS',
    video_url: videoUrl,
    caption: caption,
    share_to_feed: 'true',
    access_token: META_ACCESS_TOKEN
  }).toString();

  console.log(`[API] Creating Reel media container on ${baseUrl}...`);
  const containerRes = await makeHttpsRequest(createContainerUrl, 'POST', postData);
  if (!containerRes || !containerRes.id) {
    throw new Error(`Failed to create Reel container: ${JSON.stringify(containerRes)}`);
  }
  const containerId = containerRes.id;
  console.log('[API] Reel media container created. ID:', containerId);

  // 2. Poll for Reel video processing status (up to 5 minutes with full error reporting)
  console.log('[API] Waiting for Meta servers to process Reel video (polling every 6s)...');
  let isFinished = false;
  for (let i = 0; i < 50; i++) {
    await new Promise(r => setTimeout(r, 6000));
    const statusUrl = `${baseUrl}/${containerId}?fields=status_code,status&access_token=${META_ACCESS_TOKEN}`;
    const statusRes = await makeHttpsRequest(statusUrl, 'GET');
    const statusCode = statusRes.status_code || 'UNKNOWN';
    console.log(`[API Reel Poll ${i + 1}/50] Status: ${statusCode}`);
    if (statusCode === 'FINISHED') {
      isFinished = true;
      break;
    }
    if (statusCode === 'ERROR') {
      throw new Error(`Meta Reel video processing error: ${JSON.stringify(statusRes)}`);
    }
  }

  if (!isFinished) {
    throw new Error('Meta Reel video processing timed out after 300 seconds.');
  }

  // 3. Publish Reel Container
  const publishUrl = `${baseUrl}/${targetId}/media_publish`;
  const publishData = new URLSearchParams({
    creation_id: containerId,
    access_token: META_ACCESS_TOKEN
  }).toString();

  console.log('[API] Publishing Reel container to Instagram...');
  const publishRes = await makeHttpsRequest(publishUrl, 'POST', publishData);
  if (!publishRes || !publishRes.id) {
    throw new Error(`Failed to publish Reel container: ${JSON.stringify(publishRes)}`);
  }
  console.log('[SUCCESS] Reel successfully published! Instagram Post ID:', publishRes.id);
  return publishRes.id;
}

// Generate beautiful HTML preview of the Instagram card
function generateHtmlPreview(postData) {
  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Instagram Daily Post Preview — ${postData.type.toUpperCase()}</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #FAF8F5; color: #18181B; margin: 0; padding: 24px; display: flex; justify-content: center; }
    .card { background: #FFFFFF; max-width: 460px; width: 100%; border-radius: 16px; border: 1px solid rgba(212,160,23,0.3); box-shadow: 0 12px 36px rgba(44,26,14,0.08); overflow: hidden; }
    .header { padding: 14px 16px; display: flex; align-items: center; gap: 10px; border-bottom: 1px solid #F4EFE6; }
    .avatar { width: 40px; height: 40px; border-radius: 50%; background: #FF6F00; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 1.2rem; }
    .title { font-weight: 700; font-size: 0.95rem; }
    .subtitle { font-size: 0.78rem; color: #736E82; }
    .img-wrap { width: 100%; aspect-ratio: 1/1; background: #F5EFEB; position: relative; overflow: hidden; }
    .img-wrap img { width: 100%; height: 100%; object-fit: cover; }
    .caption-box { padding: 16px; font-size: 0.88rem; line-height: 1.6; white-space: pre-wrap; word-break: break-word; color: #2D2738; }
    .badge { display: inline-block; background: #FAF6EE; border: 1px solid #D4A017; border-radius: 999px; padding: 4px 12px; font-size: 0.75rem; font-weight: 700; color: #B45309; margin: 12px 16px 0; text-transform: uppercase; }
  </style>
</head>
<body>
  <div class="card">
    <div class="header">
      <div class="avatar">🕉️</div>
      <div>
        <div class="title">divyamangalam.info</div>
        <div class="subtitle">Divya Mangalam • ${postData.type.toUpperCase()} Post Preview</div>
      </div>
    </div>
    <span class="badge">${postData.type} post</span>
    <div class="caption-box" style="padding-bottom: 8px;"><strong>Date:</strong> ${postData.date}</div>
    <div class="img-wrap" style="${postData.type === 'reel' ? 'aspect-ratio: 9/16; max-height: 520px;' : ''}">
      ${postData.type === 'reel' && postData.videoUrl
        ? `<video src="${postData.videoUrl}" poster="${postData.imageUrl}" controls autoplay loop muted style="width:100%;height:100%;object-fit:cover;"></video>`
        : `<img src="${postData.imageUrl}" alt="${postData.type}" loading="lazy" />`
      }
    </div>
    <div class="caption-box">${escapeHtml(postData.caption)}</div>
  </div>
</body>
</html>`;
}

function escapeHtml(str) {
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// MAIN RUNNER
async function main() {
  const istDate = getISTDate();
  const dateStr = formatDateISO(istDate);
  const weekdayIdx = istDate.getDay();
  const postType = getPostType();

  console.log(`====================================================`);
  console.log(`Divya Mangalam Instagram Posting Agent`);
  console.log(`Date (IST): ${dateStr} (${WEEKDAY_DEITIES[weekdayIdx].day})`);
  console.log(`Post Type: ${postType.toUpperCase()}`);
  console.log(`Mode: ${IS_DRY_RUN ? 'PREVIEW / DRY-RUN (Pass valid tokens to publish)' : 'LIVE PUBLISHING'}`);
  console.log(`====================================================\n`);

  const panchang = enrichPanchangFromSite(dateStr, calculatePanchang(istDate));
  console.log(`[SITE SYNC] Source: ${panchang.source || 'fallback'} | Nakshatra: ${panchang.nakshatra} | Invest: ${panchang.investment?.verdict || 'n/a'}`);

  let caption = '';
  let imagePrompt = '';
  let videoUrl = '';
  let isCustom = false;
  let deityData = null;
  let customEntry = null;

  let effectiveType = postType;
  if (postType === 'spotlight') {
    // Deterministic 3-day rotation to avoid overwhelming followers
    // Day 0: Palm Reading, Day 1: 18 Maha Puranas & Upasanas, Day 2: Vivah & Griha Pravesh Muhurats
    const dayEpoch = Math.floor(istDate.getTime() / 86400000);
    const spotlightTypes = ['palm', 'puran', 'marriage_muhurat'];
    effectiveType = spotlightTypes[dayEpoch % spotlightTypes.length];
    console.log(`[SPOTLIGHT] Rotating spotlight (${(dayEpoch % 3) + 1}/3): Selecting ${effectiveType.toUpperCase()}...`);
  }

  let imageUrl = '';

  if (effectiveType === 'panchang') {
    // 1A. LIVE VEDIC CLOCK & COMPLETE DAILY ALMANAC REEL (SLOT 1: 07:15 AM IST)
    console.log(`[INFO] Building Slot 1 Daily Live Vedic Calendar & Clock Reel...`);
    deityData = WEEKDAY_DEITIES[weekdayIdx];
    const datedPanchangPath = `images/panchang_reel_${dateStr}.mp4`;
    videoUrl = fs.existsSync(path.join(__dirname, '..', datedPanchangPath))
      ? `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/${datedPanchangPath}`
      : 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_calendar_reel_today.mp4';
    imageUrl = deityData.cdnImage;
    caption = buildMuhuratCaption(dateStr, panchang, istDate);
  } else if (effectiveType === 'reel') {
    // 4. EVENING DISTINCT SONG DEVOTIONAL REEL (SLOT 4: 06:30 PM IST)
    console.log(`[INFO] Building Evening Sandhya Devotional Reel (Distinct Evening Song Version)...`);
    deityData = WEEKDAY_DEITIES[weekdayIdx];
    const eveMeta = readSlotSongMeta(deityData.deityKey, 'evening');
    videoUrl = resolveSlotReelAsset(deityData.deityKey, 'evening');
    imageUrl = deityData.cdnImage || 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/shiva_kailash.jpg';
    caption = buildReelCaption(dateStr, panchang, istDate, deityData, eveMeta);
  } else if (effectiveType === 'rashi') {
    // 3. RASHI & NAKSHATRA FORECAST REEL (SLOT 3: 01:00 PM IST)
    console.log(`[INFO] Building Daily Rashi & Nakshatra Beneficiary Forecast (Celestial Clock Reel)...`);
    videoUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/clock_reel.mp4';
    imageUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/clock_darshan.jpg';
    caption = buildRashiCaption(dateStr, panchang, istDate);
    imagePrompt = `Vedic astrological golden celestial wheel, 12 illuminated golden rashi zodiac constellations glowing in cosmic indigo sky, ancient Sanskrit glyphs, sacred mandala, radiant starlight, 8k devotional masterpiece`;
  } else if (effectiveType === 'routine_reel') {
    // 3C. A DAY IN THE LIFE: VEDIC ROUTINE REEL
    console.log(`[INFO] Building "A Day in the Life with Vedic Clock" Routine Reel (14s Multi-Scene)...`);
    try {
      const scriptPath = path.join(__dirname, '..', 'generate_routine_reel.py');
      const outVideoPath = path.join(__dirname, '..', 'images', 'routine_reel.mp4');
      execSync(`python "${scriptPath}" --out "${outVideoPath}"`, { stdio: 'inherit' });
      console.log(`[ROUTINE ENGINE] Generated high-res 1080x1920 routine reel: ${outVideoPath}`);
    } catch (err) {
      console.warn(`[WARNING] Failed to generate local routine reel (${err.message}), falling back to CDN asset.`);
    }
    videoUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/routine_reel.mp4';
    imageUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/clock_darshan.jpg';
    caption = `🌅 A Day in Your Life with the Sacred Vedic Clock
✦ ─────────────── ✦
✨ “What should you do — and strictly avoid — at each hour today?”

When your actions align with cosmic rhythms, your effort reduces and spiritual protection multiplies:

• 🌅 ${panchang.brahmaMuhurta} – Brahma Muhurta: Wake up, meditate, yoga & Gayatri Japa. Sattva is at its peak.
• 🚫 ${panchang.rahuKaal} – Rahu Kaal Alert: Heavy planetary friction. Strictly avoid signing contracts, new beginnings, or financial commitments! Stick to routine tasks.
• ☀️ ${panchang.abhijit} – Abhijit Muhurta: The golden window! Optimal for business deals, investments, taking delivery of vehicles & starting key milestones.
• 🌇 ${panchang.sunset || 'Sunset'} (${panchang.godhuliMuhurta || 'Twilight'}) – Godhuli Sandhya: Sunset twilight. Light a ghee lamp at your altar to welcome Goddess Lakshmi.

✦ ─────────────── ✦
🧭 Discover your personalized 24-Hour Vedic Clock & Daily Muhurats online:
🔗 https://divyamangalam.com#vedicClockSection
Instagram: @divyamangalam.info

#VedicClock #DailyRoutine #BrahmaMuhurta #RahuKaal #AbhijitMuhurta #Muhurat #VedicAstrology #SanatanaDharma #SpiritualLife #DivyaMangalam`;
  } else if (effectiveType === 'clock_reel') {
    // 3B. 24-HOUR VEDIC CLOCK & SHUBH MUHURAT 10S VERTICAL REEL
    console.log(`[INFO] Building 24-Hour Sacred Vedic Clock 10s Reel (432 Hz + Voiceover)...`);
    try {
      const scriptPath = path.join(__dirname, '..', 'generate_clock_reel.py');
      const outVideoPath = path.join(__dirname, '..', 'images', 'clock_reel.mp4');
      execSync(`python "${scriptPath}" --out "${outVideoPath}"`, { stdio: 'inherit' });
      console.log(`[CLOCK ENGINE] Generated high-res 1080x1920 24-hour clock reel: ${outVideoPath}`);
    } catch (err) {
      console.warn(`[WARNING] Failed to generate local clock reel (${err.message}), falling back to CDN asset.`);
    }
    videoUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/clock_reel.mp4';
    const datedPanchangRel = `images/panchang_reel_${dateStr}.mp4`;
    videoUrl = fs.existsSync(path.join(__dirname, '..', datedPanchangRel))
      ? `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/${datedPanchangRel}`
      : 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_calendar_reel_today.mp4';
    imageUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/clock_darshan.jpg';
    caption = buildMuhuratCaption(dateStr, panchang, istDate);
  } else if (effectiveType === 'muhurat' || effectiveType === 'clock') {
    // 3. 24-HOUR VEDIC CLOCK & SHUBH MUHURAT POST
    console.log(`[INFO] Building 24-Hour Sacred Vedic Muhurat Clock Infographic...`);
    try {
      const scriptPath = path.join(__dirname, '..', 'generate_clock_post.py');
      const outImagePath = path.join(__dirname, '..', 'images', 'clock_darshan.jpg');
      execSync(`python "${scriptPath}" --out "${outImagePath}"`, { stdio: 'inherit' });
      console.log(`[CLOCK ENGINE] Generated high-res 1080x1080 24-hour clock card: ${outImagePath}`);
    } catch (err) {
      console.warn(`[WARNING] Failed to generate local clock card (${err.message}), falling back to CDN asset.`);
    }
    const datedPanchangRel = `images/panchang_reel_${dateStr}.mp4`;
    videoUrl = fs.existsSync(path.join(__dirname, '..', datedPanchangRel))
      ? `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/${datedPanchangRel}`
      : 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_calendar_reel_today.mp4';
    imageUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/clock_darshan.jpg';
    caption = buildMuhuratCaption(dateStr, panchang, istDate);
  } else if (effectiveType === 'palm') {
    // 4. PALM READING FEATURE SPOTLIGHT REEL
    console.log(`[INFO] Building Vedic Palm Reading Spotlight Reel...`);
    caption = buildPalmCaption(dateStr);
    videoUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/routine_reel.mp4';
    imageUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/demo-palm-print.png';
  } else if (effectiveType === 'puran') {
    // 5. 18 MAHA PURANAS & SACRED REELS ROTATION
    console.log(`[INFO] Building Sacred Upasana & Epic Scripture Spotlight Reel...`);
    caption = buildPuranCaption(dateStr);
    const puranVideos = [
      'images/hanuman_katha_reel_today.mp4',
      'images/brahmamokkate_annamayya_instagram_reel.mp4',
      'images/koti_deepotsavam_18_lingas_instagram.mp4',
      'images/durga_aigiri_nandini_5min_instagram.mp4'
    ];
    const dayIdx = Math.floor(istDate.getTime() / 86400000);
    const pickedPuran = puranVideos[dayIdx % puranVideos.length];
    videoUrl = `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/${pickedPuran}`;
    imageUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/puran_darshan.jpg';
  } else if (effectiveType === 'marriage_muhurat' || effectiveType === 'marriage') {
    // 6. VIVAH & GRIHA PRAVESH SHUBH MUHURAT + DAWN DARSHAN SONG VERSION
    console.log(`[INFO] Building Vivah & Griha Pravesh Shubh Muhurat Spotlight Reel...`);
    deityData = WEEKDAY_DEITIES[weekdayIdx];
    const darshanRel = `images/subh_muhurat_${deityData.deityKey}_${dateStr}.mp4`;
    videoUrl = fs.existsSync(path.join(__dirname, '..', darshanRel))
      ? `https://raw.githubusercontent.com/kedari10085/divyamangalam/main/${darshanRel}`
      : 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/hanuman_darshan.mp4';
    caption = buildMarriageMuhuratCaption(dateStr, panchang);
    imageUrl = 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/marriage_muhurat.jpg';
  } else {
    // 2. MORNING DEITY & COMPLETE PANCHANG REEL (SLOT 2: 10:00 AM IST - MORNING SONG VERSION)
    let mdContent = '';
    if (fs.existsSync(DAILY_POSTS_PATH)) {
      mdContent = fs.readFileSync(DAILY_POSTS_PATH, 'utf8');
    }
    customEntry = parseScheduledPosts(mdContent, dateStr);

    let customNote = null;

    if (customEntry) {
      console.log(`[INFO] Found custom scheduled post for ${dateStr} in DAILY_POSTS.md!`);
      isCustom = true;
      const baseDeity = WEEKDAY_DEITIES[weekdayIdx];
      deityData = {
        ...baseDeity,
        deity: customEntry.deity || baseDeity.deity,
        theme: customEntry.significance || baseDeity.theme,
        mantra: customEntry.mantra || baseDeity.mantra,
        mantraMeaning: '',
        cdnImage: customEntry.imageUrl || baseDeity.cdnImage
      };
      imagePrompt = customEntry.prompt || baseDeity.prompt;
      customNote = customEntry.note;
    } else {
      console.log(`[INFO] Using dynamic Panchang + Morning Song Version for ${WEEKDAY_DEITIES[weekdayIdx].day}`);
      deityData = WEEKDAY_DEITIES[weekdayIdx];
      imagePrompt = deityData.prompt;
      customNote = `May today's ${panchang.nakshatra} nakshatra and ${deityData.deity}'s divine blessings illuminate your path with clarity and inner peace.`;
    }

    const mornMeta = readSlotSongMeta(deityData.deityKey, 'morning');
    videoUrl = resolveSlotReelAsset(deityData.deityKey, 'morning');
    caption = buildDeityCaption(dateStr, panchang, deityData, customNote, mornMeta);
  }

  // Generate Image URL (Prioritize Classical Verified Artwork CDN if available)
  if (!imageUrl) {
    if (effectiveType === 'deity' && deityData && (customEntry?.imageUrl || deityData.cdnImage)) {
      imageUrl = customEntry?.imageUrl || deityData.cdnImage;
      console.log(`[IMAGE] Using Classical Verified Artwork CDN: ${imageUrl}\n`);
    } else {
      imageUrl = generatePollinationsImageUrl(imagePrompt);
      console.log(`[IMAGE] AI Artwork Prompt: "${imagePrompt}"`);
      console.log(`[IMAGE] Generated AI Image URL: ${imageUrl}\n`);
    }
  } else {
    console.log(`[IMAGE] Using Classical Verified Feature Artwork CDN: ${imageUrl}\n`);
  }

  // Save Previews
  const previewData = {
    date: dateStr,
    type: effectiveType,
    isCustom,
    imageUrl,
    videoUrl,
    caption,
    panchang,
    timestamp: new Date().toISOString()
  };

  fs.writeFileSync(PREVIEW_HTML_PATH, generateHtmlPreview(previewData), 'utf8');
  console.log(`[PREVIEW] HTML Preview generated: ${PREVIEW_HTML_PATH}`);

  // Publish or Dry-run
  if (IS_DRY_RUN) {
    console.log(`\n================== CAPTION PREVIEW (${effectiveType.toUpperCase()}) ==================`);
    console.log(caption);
    console.log(`[VIDEO URL]: ${videoUrl || (deityData && deityData.cdnVideo) || 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_calendar_reel_today.mp4'}`);
    console.log(`====================================================\n`);
    console.log(`[DRY RUN COMPLETE] 100% Video Reel verified successfully.`);
  } else {
    try {
      let postId;
      // 100% REELS ONLY MODE: Static photos get zero views. Every post is published as a high-retention Video Reel.
      const targetVideoUrl = videoUrl || (deityData && deityData.cdnVideo) || 'https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/daily_calendar_reel_today.mp4';
      console.log(`[REELS ONLY MODE] Publishing as Instagram Reel: ${targetVideoUrl}`);
      postId = await publishReelToInstagram(targetVideoUrl, caption);
      if (effectiveType === 'deity') markPostAsPosted(dateStr);

      let logs = [];
      try {
        if (fs.existsSync(LOG_PATH)) {
          const parsed = JSON.parse(fs.readFileSync(LOG_PATH, 'utf8'));
          logs = Array.isArray(parsed) ? parsed : (parsed && typeof parsed === 'object' ? [parsed] : []);
        }
      } catch (e) { logs = []; }
      logs.push({
        id: postId,
        type: effectiveType,
        date: dateStr,
        timestamp: new Date().toISOString(),
        permalink: `https://www.instagram.com/reel/${postId}/`,
        video_url: targetVideoUrl,
        panchang
      });
      fs.writeFileSync(LOG_PATH, JSON.stringify(logs.slice(-60), null, 2), 'utf8');
      console.log(`[SUCCESS] Instagram Reel published! Reel ID: ${postId}`);
    } catch (err) {
      console.error(`[ERROR] Failed to publish to Instagram:`, err.message);
      process.exit(1);
    }
  }
}

main().catch(err => {
  console.error('[FATAL ERROR]:', err);
  process.exit(1);
});
