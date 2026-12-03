#!/usr/bin/env node
/**
 * fetch_divyamangalam_panchang.js
 * =================================
 * Canonical Panchang, 24-Hour Vedic Clock, Investment Muhurat & Day Speciality
 * extractor powered directly by https://divyamangalam.com/ (with local fallback).
 *
 * Usage:
 *   node scripts/fetch_divyamangalam_panchang.js [YYYY-MM-DD] [cityKey]
 */

const fs = require('fs');
const path = require('path');
const https = require('https');
const vm = require('vm');

const ROOT_DIR = path.join(__dirname, '..');
const SITE_BASE = 'https://divyamangalam.com';

function fetchTextHttps(url, timeoutMs = 8000) {
  return new Promise((resolve, reject) => {
    const req = https.get(url, { timeout: timeoutMs, headers: { 'User-Agent': 'DivyaMangalam-Sync/1.0' } }, (res) => {
      if (res.statusCode !== 200) {
        res.resume();
        return reject(new Error(`HTTP ${res.statusCode} for ${url}`));
      }
      let data = '';
      res.setEncoding('utf8');
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => resolve(data));
    });
    req.on('timeout', () => { req.destroy(new Error(`Timeout fetching ${url}`)); });
    req.on('error', reject);
  });
}

async function loadModuleSource(relName) {
  const remoteUrl = `${SITE_BASE}/${relName}`;
  try {
    const code = await fetchTextHttps(remoteUrl, 8000);
    if (code && code.length > 200) {
      return { code, origin: 'live_site' };
    }
  } catch (_) {
    // Graceful fallback to identical files inside repo if offline
  }
  const localPath = path.join(ROOT_DIR, relName);
  return { code: fs.readFileSync(localPath, 'utf8'), origin: 'local_repo' };
}

function getISTDateString() {
  const now = new Date();
  const ist = new Date(now.getTime() + (now.getTimezoneOffset() * 60000) + 5.5 * 3600000);
  const y = ist.getFullYear();
  const m = String(ist.getMonth() + 1).padStart(2, '0');
  const d = String(ist.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function fmtChoghadiyaTime(dtUtcShifted) {
  // panchang.js getChoghadiya() uses getCitySunriseSunset() UTC-shifted Date objects
  const totalMin = dtUtcShifted.getUTCHours() * 60 + dtUtcShifted.getUTCMinutes();
  const h24 = Math.floor(totalMin / 60) % 24;
  const min = totalMin % 60;
  const ampm = h24 >= 12 ? 'PM' : 'AM';
  const h12 = h24 % 12 || 12;
  return `${h12}:${String(min).padStart(2, '0')} ${ampm}`;
}

function formatHourRange(s, e) {
  return `${s.startStr} – ${s.endStr}`;
}

function deriveDaySpeciality(dateStr, dayName, tithiName, pakshaShort, nakName, festivals, specialYogas, gana) {
  const highlights = [];

  if (festivals && festivals.length > 0) {
    highlights.push(...festivals);
  }
  if (specialYogas && specialYogas.length > 0) {
    highlights.push(...specialYogas.map((y) => y.nameEn));
  }

  // Classical Lunar Tithi + Vara Upasana significance
  if (tithiName === 'Ekadashi') {
    highlights.push('Ekadashi Vrat — Supreme Sri Vishnu Upasana & Fasting');
  } else if (tithiName === 'Purnima' || (tithiName.includes('Purnima') && pakshaShort === 'Shukla')) {
    highlights.push('Purnima — Satyanarayana Puja & Full Moon Meditation');
  } else if (tithiName === 'Amavasya' || (tithiName.includes('Amavasya') && pakshaShort === 'Krishna')) {
    highlights.push('Amavasya — Pitru Tarpanam & Quiet Inner Reflection');
  } else if (tithiName === 'Trayodashi') {
    highlights.push('Pradosham Tithi — Sacred Evening Shiva Darshan');
  } else if (tithiName === 'Chaturthi') {
    highlights.push(pakshaShort === 'Krishna' ? 'Sankashti Chaturthi — Lord Ganesha Upasana' : 'Vinayaka Chaturthi — Lord Ganesha Blessings');
  } else if (tithiName === 'Chaturdashi' && pakshaShort === 'Krishna') {
    highlights.push('Masik Shivaratri — Sacred Shiva Abhishekam');
  } else if (tithiName === 'Ashtami') {
    highlights.push(pakshaShort === 'Krishna' ? 'Kalashtami — Bhairava & Shakti Protection' : 'Durgashtami — Devi Upasana');
  } else if (tithiName === 'Shashthi') {
    highlights.push('Skanda Shashthi Tithi — Lord Murugan Grace');
  } else if (tithiName === 'Saptami') {
    highlights.push(dayName === 'Monday'
      ? 'Somavara Saptami — Chandra-Shiva Abhishekam & Inner Clarity'
      : 'Ratha / Surya Saptami Tithi — Sun Vitality & Gratitude');
  }

  const varaMap = {
    Sunday: 'Ravivara (Surya Arghya & Leadership)',
    Monday: 'Somavara (Shiva Abhishekam & Peace of Mind)',
    Tuesday: 'Mangalavara (Hanuman Chalisa & Strength)',
    Wednesday: 'Budhavara (Ganesha Wisdom & Trade)',
    Thursday: 'Guruvara (Vishnu Sahasranama & Prosperity)',
    Friday: 'Shukravara (Mahalakshmi Deepa Aradhana)',
    Saturday: 'Shanivara (Venkateswara Seva & Karma Balance)',
  };

  if (highlights.length === 0) {
    highlights.push(varaMap[dayName] || `${dayName} Devotional Observance`);
  }

  const ganaShort = gana && gana.titleEn ? gana.titleEn : '';
  const title = highlights[0];
  const secondary = highlights.length > 1 ? highlights.slice(1, 3).join(' | ') : '';
  const detail = [secondary, ganaShort ? `Star Nature: ${ganaShort}` : ''].filter(Boolean).join(' • ');
  return { title, detail, list: highlights };
}

function summarizeInvestmentGuidance(evalSwarna, evalSampatti, evalVyapar, goodChoghadiyas, abhijitStr, vijayaStr, rahuStr, nakGana) {
  const bestChogText = goodChoghadiyas.length > 0
    ? goodChoghadiyas.map((c) => `${c.label} (${c.range})`).slice(0, 2).join(', ')
    : abhijitStr;

  const scores = [
    { label: 'Property/Land', res: evalSampatti },
    { label: 'Business/Trade', res: evalVyapar },
    { label: 'Gold/Bullion', res: evalSwarna },
  ];
  const top = [...scores].sort((a, b) => b.res.score - a.res.score)[0];

  let verdict;
  if (evalVyapar.score >= 65 || evalSwarna.score >= 65) {
    verdict = `Favorable (${top.label}: ${top.res.rating})`;
  } else if (evalSampatti.score >= 65) {
    verdict = `Selective (${top.label} Favorable; Caution on Gold)`;
  } else {
    verdict = `Routine Only (${nakGana.titleEn || 'Sharp Star'})`;
  }

  const bestWindow = `${bestChogText} | Abhijit: ${abhijitStr}`;
  const cardLine1 = `Gold: ${evalSwarna.rating} | Property: ${evalSampatti.rating} | Deals: ${evalVyapar.rating}`;
  const cardLine2 = `Best Invest Window: ${goodChoghadiyas[0] ? `${goodChoghadiyas[0].label} (${goodChoghadiyas[0].range})` : abhijitStr}`;
  const audioAdvice = (
    `For financial decisions and investments today: ` +
    `Gold purchase is rated ${evalSwarna.rating}, Property is ${evalSampatti.rating}, and Business deals are ${evalVyapar.rating}. ` +
    `The cleanest daytime investment windows are ${goodChoghadiyas[0] ? `${goodChoghadiyas[0].label} Choghadiya from ${goodChoghadiyas[0].range}, and ` : ''}` +
    `Abhijit Muhurta from ${abhijitStr}. Strictly avoid major financial commitments during Rahu Kaal from ${rahuStr}.`
  );

  return {
    verdict,
    best_window: bestWindow,
    best_choghadiya: bestChogText,
    vijaya_muhurta: vijayaStr,
    gold_rating: `${evalSwarna.rating} (${evalSwarna.score}/100)`,
    property_rating: `${evalSampatti.rating} (${evalSampatti.score}/100)`,
    business_rating: `${evalVyapar.rating} (${evalVyapar.score}/100)`,
    card_line_1: cardLine1,
    card_line_2: cardLine2,
    audio_advice: audioAdvice,
  };
}

async function computeFromDivyaMangalam(dateStr, cityKey = 'nellore') {
  const [astroSrc, panchangSrc, clockSrc, muhuratSrc] = await Promise.all([
    loadModuleSource('astronomy.browser.min.js'),
    loadModuleSource('panchang.js'),
    loadModuleSource('vedic-clock.js'),
    loadModuleSource('muhurat.js'),
  ]);

  const sandbox = {
    console,
    Date,
    Math,
    Object,
    Array,
    String,
    Number,
    parseInt,
    parseFloat,
    isNaN,
    JSON,
    Intl,
    window: {},
    self: {},
  };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);

  // Load Astronomy, PANCHANG, VEDIC_CLOCK, MUHURAT into shared site context
  vm.runInContext(
    `${astroSrc.code}\n;globalThis.Astronomy = (typeof Astronomy !== 'undefined' ? Astronomy : (typeof module !== 'undefined' && module.exports ? module.exports : undefined));`,
    sandbox
  );
  // Pre-export sandbox modules cleanly
  const runModuleCode = (code) => {
    const mod = { exports: {} };
    sandbox.module = mod;
    sandbox.exports = mod.exports;
    vm.runInContext(code, sandbox);
    return mod.exports;
  };

  if (!sandbox.Astronomy) {
    sandbox.Astronomy = runModuleCode(astroSrc.code);
  }
  const pMod = runModuleCode(panchangSrc.code);
  sandbox.PANCHANG = pMod.PANCHANG || sandbox.window.PANCHANG;
  const cMod = runModuleCode(clockSrc.code);
  sandbox.VEDIC_CLOCK = cMod || sandbox.self.VEDIC_CLOCK || sandbox.window.VEDIC_CLOCK;
  const mMod = runModuleCode(muhuratSrc.code);
  sandbox.MUHURAT = mMod.MUHURAT || sandbox.window.MUHURAT;

  const dtIST = new Date(`${dateStr}T08:30:00+05:30`);
  const p = sandbox.PANCHANG.getPanchang(dtIST, cityKey);
  const pf = sandbox.PANCHANG.getPanchangForDate(dtIST);
  const clockData = sandbox.VEDIC_CLOCK.calculateDayMuhuratWindows(dateStr, cityKey);

  const segMap = {};
  for (const seg of clockData.segments) {
    segMap[seg.id] = seg;
  }

  // Choghadiya auspicious windows during daylight
  const chog = sandbox.PANCHANG.getChoghadiya(p.sunrise, p.sunset);
  const rahuStartH = segMap.rahu ? segMap.rahu.startH : -1;
  const rahuEndH = segMap.rahu ? segMap.rahu.endH : -1;
  const yamaStartH = segMap.yama ? segMap.yama.startH : -1;
  const yamaEndH = segMap.yama ? segMap.yama.endH : -1;

  const fmtHour12 = (decH) => {
    const tot = Math.round(((decH % 24) + 24) % 24 * 60);
    const h24 = Math.floor(tot / 60) % 24;
    const min = tot % 60;
    return `${h24 % 12 || 12}:${String(min).padStart(2, '0')} ${h24 >= 12 ? 'PM' : 'AM'}`;
  };

  const goodChoghadiyas = [];
  for (const item of chog.day) {
    if (!['Amrit', 'Labh', 'Shubh'].includes(item.label)) continue;
    let sH = item.start.getUTCHours() + item.start.getUTCMinutes() / 60;
    const eH = item.end.getUTCHours() + item.end.getUTCMinutes() / 60;
    // Skip or trim overlaps with inauspicious Rahu Kaal or Yamagandam
    const rahuOv = Math.max(0, Math.min(eH, rahuEndH) - Math.max(sH, rahuStartH));
    const yamaOv = Math.max(0, Math.min(eH, yamaEndH) - Math.max(sH, yamaStartH));
    if (rahuOv > 0.35 || yamaOv > 0.35) continue;
    if (rahuStartH <= sH && sH < rahuEndH) sH = rahuEndH;
    if (yamaStartH <= sH && sH < yamaEndH) sH = yamaEndH;
    if (eH - sH < 0.5) continue;
    goodChoghadiyas.push({
      label: item.label,
      range: `${fmtHour12(sH)} – ${fmtHour12(eH)}`,
    });
  }

  // Evaluate investments & key events
  const evalSwarna = sandbox.MUHURAT.evaluateDay(dtIST, 'swarna');
  const evalSampatti = sandbox.MUHURAT.evaluateDay(dtIST, 'sampatti');
  const evalVyapar = sandbox.MUHURAT.evaluateDay(dtIST, 'vyapar');
  const nakGana = sandbox.MUHURAT.getNakshatraGana(p.nakshatra.name);
  const specialYogas = sandbox.MUHURAT.checkSpecialYogas(dtIST.getDay(), p.tithi.name, p.nakshatra.name);

  const abhijitStr = segMap.abhijit ? formatHourRange(segMap.abhijit) : `${p.abhijit.start} – ${p.abhijit.end}`;
  const brahmaStr = segMap.brahma ? formatHourRange(segMap.brahma) : '04:43 AM – 05:31 AM';
  const amChog = goodChoghadiyas.find((c) => c.label === 'Amrit');
  const firstChog = goodChoghadiyas[0];
  const amritStr = amChog
    ? `${amChog.range} (Amrit Choghadiya)`
    : (firstChog ? `${firstChog.range} (${firstChog.label} Choghadiya)` : 'Check Choghadiya Windows');
  const vijayaStr = segMap.vijaya ? formatHourRange(segMap.vijaya) : '01:54 PM – 02:40 PM';
  const godhuliStr = segMap.godhuli ? formatHourRange(segMap.godhuli) : '05:18 PM – 06:06 PM';
  const rahuStr = segMap.rahu ? formatHourRange(segMap.rahu) : `${p.rahukaal.start} – ${p.rahukaal.end}`;
  const yamaStr = segMap.yama ? formatHourRange(segMap.yama) : '10:35 AM – 12:00 PM';
  const gulikaStr = segMap.gulika ? formatHourRange(segMap.gulika) : '01:26 PM – 02:51 PM';

  const speciality = deriveDaySpeciality(
    dateStr,
    p.dayName,
    p.tithi.name,
    p.tithi.pakshaShort,
    p.nakshatra.name,
    pf.festivals || [],
    specialYogas,
    nakGana
  );

  const investment = summarizeInvestmentGuidance(
    evalSwarna,
    evalSampatti,
    evalVyapar,
    goodChoghadiyas,
    abhijitStr,
    vijayaStr,
    rahuStr,
    nakGana
  );

  const rashiList = sandbox.PANCHANG.RASIS;
  const moonRashiIdx = Math.max(0, rashiList.indexOf(p.rasi));
  const rawClockSvg = sandbox.VEDIC_CLOCK.renderSvgClock(clockData, null);

  return {
    source: panchangSrc.origin === 'live_site' ? 'divyamangalam.com_live' : 'divyamangalam.com_local',
    date: dateStr,
    city: cityKey,
    day_en: p.dayName,
    sanskrit_vara: clockData.sanskritVara,
    sunrise: p.sunriseStr,
    sunset: p.sunsetStr,
    tithi_live: `${p.tithi.name} (${p.tithi.pakshaShort} Paksha)`,
    nakshatra_live: `${p.nakshatra.name} (Pada ${p.nakshatra.pada})`,
    nakshatra_name: p.nakshatra.name,
    yoga_live: p.yoga,
    karana: p.karana,
    moon_rashi: p.rasi,
    moon_rashi_idx: moonRashiIdx,
    overall_score: p.overallScore,
    brahma_muhurta: brahmaStr,
    abhijit: abhijitStr,
    amrit_kaal: amritStr,
    vijaya_muhurta: vijayaStr,
    godhuli_muhurta: godhuliStr,
    rahu_kaal: rahuStr,
    yamagandam: yamaStr,
    gulika: gulikaStr,
    choghadiya_good: goodChoghadiyas,
    festivals: pf.festivals || [],
    speciality,
    investment,
    actions: clockData.actionMatrix || [],
    clock: {
      origin: clockSrc.origin,
      sunrise_h: clockData.sunriseH,
      sunset_h: clockData.sunsetH,
      sunrise_str: clockData.sunriseStr,
      sunset_str: clockData.sunsetStr,
      disha_shool: clockData.dishaShool,
      segments: (clockData.segments || []).map((s) => ({
        id: s.id,
        name: s.name,
        short_name: s.shortName,
        type: s.type,
        start_h: s.startH,
        end_h: s.endH,
        time_range: s.timeRangeStr,
        color: s.color,
        stroke_color: s.strokeColor,
        deity: s.deity,
      })),
      svg: rawClockSvg,
    },
  };
}

if (require.main === module) {
  const dateArg = process.argv[2] || getISTDateString();
  const cityArg = process.argv[3] || 'nellore';
  computeFromDivyaMangalam(dateArg, cityArg)
    .then((res) => {
      process.stdout.write(JSON.stringify(res, null, 2) + '\n');
    })
    .catch((err) => {
      console.error('[fetch_divyamangalam_panchang ERROR]', err);
      process.exit(1);
    });
}

module.exports = { computeFromDivyaMangalam };
