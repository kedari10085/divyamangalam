#!/usr/bin/env python3
"""
Divya Mangalam — Multi-Song Humanoid Motion Devotional Video Engine
====================================================================
Replaces static circular artwork with full-bleed 3D/CGI humanoid devotional
motion clips (`ai_clips/`), rotating daily/weekly across curated devotional
stotrams per deity, paired with OpenType DirectWrite Sanskrit/Telugu lyrics
and crisp non-overlapping layout.

Supports both vertical 9:16 Reels/Shorts (`--mode shorts`) and widescreen
16:9 YouTube Master (`--mode landscape`).
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import subprocess
import sys
import tempfile
from typing import Any

for _mod, _pkg in [("cv2", "opencv-python-headless"), ("numpy", "numpy")]:
    try:
        __import__(_mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", _pkg], check=False)

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import ui_canvas_helper as _uch

try:
    from cinema_engine import detect_best_video_encoder
except Exception:
    def detect_best_video_encoder(ffmpeg_exe: str) -> list[str]:
        return ["-c:v", "libx264", "-preset", "medium", "-crf", "20"]


# ---------------------------------------------------------------------------
# Multi-Song Rotating Catalog with Humanoid Motion Clip Pairing
# ---------------------------------------------------------------------------
DEITY_CATALOG: dict[str, dict[str, Any]] = {
    "shiva": {
        "name": "Lord Shiva (Someshwara)",
        "vara": "SOMAVARA • LORD SHIVA",
        "accent": [56, 189, 248, 255],
        "accent_soft": [186, 230, 253, 255],
        "particle_rgb": (140, 220, 255),
        "fallback_art": "shiva_kailash.jpg",
        "songs": [
            {
                "id": "bilvashtakam",
                "title": "SRI BILVASHTAKAM",
                "stotram_native": "॥ श्री बिल्वाष्टकम् ॥",
                "music": "shiva_bilvashtakam.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "6rJExE8HGVg",
                "motion_clips": ["shiva_motion_1.mp4", "shiva_motion_2.mp4"],
                "verses": [
                    ("त्रिदलं त्रिगुणाकारं त्रिनेत्रं च त्रियायुधम्", "Tridalam Trigunakaram Trinetram cha Triyayudham", "Sacred three-leafed Bilva embodying three gunas and Shiva's three eyes"),
                    ("त्रिजन्मपापसंहारं एकबिल्वं शिवार्पणम्", "Trijanma Papa Samharam Ekabilvam Shivarpanam", "Destroying three lifetimes of karma — one Bilva offered to Shiva"),
                    ("अखण्डबिल्वपत्रेण पूजिते नन्दिकेश्वरे", "Akhanda Bilva Patrena Pujite Nandikeshvare", "By worshipping Nandikeshvara with unbroken Bilva leaves"),
                    ("शुद्ध्यन्ति सर्वपापेभ्यो एकबिल्वं शिवार्पणम्", "Shuddhyanti Sarva Papebhyo Ekabilvam Shivarpanam", "All inner impurities are cleansed through devotion to Mahadev"),
                ],
            },
            {
                "id": "shiva_tandava",
                "title": "SHIVA TANDAVA STOTRAM",
                "stotram_native": "॥ श्री शिव ताण्डव स्तोत्रम् ॥",
                "music": "shiva_tandava.mp3",
                "audio_start_sec": 16,
                "yt_fallback": "",
                "motion_clips": ["shiva_motion_2.mp4", "shiva_motion_1.mp4"],
                "verses": [
                    ("जटाटवीगलज्जलप्रवाहपावितस्थले", "Jatatavi galajjala pravaha pavita sthale", "Whose sacred neck is consecrated by flowing Ganga waters"),
                    ("गलेऽवलम्ब्य लम्बितां भुजङ्गतुङ्गमालिकाम्", "Gale avalambya lambitam bhujanga tunga malikam", "Adorned with the divine serpent garland Vasuki around His neck"),
                    ("डमड्डमड्डमड्डमन्निनादवड्डमर्वयं", "Damad damad damad daman ninada vad damarvayam", "Sounding the cosmic damaru beat across all three worlds"),
                    ("चकार चण्डताण्डवं तनोतु नः शिवः शिवम्", "Chakara chanda tandavam tanotu nah Shivah Shivam", "May Lord Shiva of cosmic Tandava bestow supreme peace upon us"),
                ],
            },
            {
                "id": "karpoora_gauram",
                "title": "KARPOORA GAURAM KARUNAVATARAM",
                "stotram_native": "॥ कर्पूरगौरं करुणावतारम् ॥",
                "music": "shiva_karpoora_gauram.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "-TA75qHlyK4",
                "motion_clips": ["shiva_motion_1.mp4", "shiva_motion_2.mp4"],
                "verses": [
                    ("कर्पूरगौरं करुणावतारम्", "Karpoora Gauram Karunavataram", "Pure white like camphor, the very incarnation of compassion"),
                    ("संसारसारं भुजगेन्द्रहारम्", "Samsara Saram Bhujagendra Haram", "Essence of the universe wearing the serpent king as garland"),
                    ("सदा वसन्तं हृदयारविन्दे", "Sada Vasantam Hridayaravinde", "Ever dwelling joyfully within the lotus of every heart"),
                    ("भवं भवानीसहितं नमामि", "Bhavam Bhavani Sahitam Namami", "Together with Mother Parvati, I bow to Lord Shankara"),
                ],
            },
            {
                "id": "lingashtakam",
                "title": "SRI LINGASHTAKAM",
                "stotram_native": "॥ श्री लिङ्गाष्टकम् ॥",
                "music": "karthika_lingashtakam_hq.mp3",
                "audio_start_sec": 12,
                "yt_fallback": "",
                "motion_clips": ["shiva_motion_2.mp4", "shiva_motion_1.mp4"],
                "verses": [
                    ("ब्रह्ममुरारिसुरार्चितलिङ्गम्", "Brahma Murari Surarchita Lingam", "Adored by Brahma, Vishnu, and all celestial Devas"),
                    ("निर्मलभासितशोभितलिङ्गम्", "Nirmala Bhasita Shobhita Lingam", "Radiant with pure white vibhuti and divine serenity"),
                    ("जन्मजदुःखविनाशकलिङ्गम्", "Janmaja Duhkha Vinashaka Lingam", "Dissolver of the sorrows of countless worldly births"),
                    ("तत्प्रणमामि सदाशिवलिङ्गम्", "Tat Pranamami Sadashiva Lingam", "To that Eternal auspicious Sadashiva Lingam I bow in devotion"),
                ],
            },
            {
                "id": "kalabhairava_ashtakam",
                "title": "KALABHAIRAVA ASHTAKAM (KASHI)",
                "stotram_native": "॥ श्री कालभैरव अष्टकम् ॥",
                "music": "popular/kalabhairava_ashtakam_pd.mp3",
                "audio_start_sec": 16,
                "yt_fallback": "",
                "motion_clips": ["shiva_motion_2.mp4", "shiva_motion_1.mp4"],
                "story_scenes": [
                    "unique/kashi_1_ghat_aarti.jpg",
                    "unique/kashi_2_kalabhairava.jpg",
                    "unique/kashi_3_kalachakra.jpg",
                    "unique/kashi_4_lingam_abhishekam.jpg",
                ],
                "verses": [
                    ("देवराजसेव्यमानपावनाङ्घ्रिपङ्कजम्", "Devaraja Sevyamana Pavananghri Pankajam", "Adored by celestial kings at ancient Kashi's sacred ghats"),
                    ("भानुकोटिभास्वरं भवाब्धितारकं परम्", "Bhanukoti Bhasvaram Bhavabdhi Tarakam Param", "Radiant as a crore suns, fearless Savior across samsara"),
                    ("धर्मसेतुपालकं त्वधर्ममार्गनाशकम्", "Dharmasetu Palakam Tvadharmamarga Nashakam", "Guardian of cosmic Dharma and master of the Kala Chakra"),
                    ("काशीपुराधिनाथ कालभैरवं भजे", "Kashipuradhinatha Kalabhairavam Bhaje", "We worship Lord Kalabhairava, Sovereign Protector of Kashi"),
                ],
            },
            {
                "id": "shiva_panchakshari",
                "title": "SHIVA PANCHAKSHARI STOTRAM",
                "stotram_native": "॥ श्री शिवपञ्चाक्षर स्तोत्रम् ॥",
                "music": "karthika/shivapanchakshari.mp3",
                "audio_start_sec": 8,
                "yt_fallback": "",
                "motion_clips": ["shiva_motion_1.mp4", "shiva_motion_2.mp4"],
                "verses": [
                    ("नागेन्द्रहाराय त्रिलोचनाय", "Nagendra Haraya Trilochanaya", "Adorned with the king of serpents, the Three-Eyed Lord"),
                    ("भस्माङ्गरागाय महेश्वराय", "Bhasmangaragaya Maheshvaraya", "Radiant with sacred vibhuti, Supreme Lord Maheshvara"),
                    ("नित्याय शुद्धाय दिगम्बराय", "Nityaya Shuddhaya Digambaraya", "Eternal, pure, and infinite as the cosmic sky"),
                    ("तस्मै नकाराय नमः शिवाय", "Tasmai Nakaraya Namah Shivaya", "Salutations to Lord Shiva embodied in sacred Na-Ma-Shi-Va-Ya"),
                ],
            },
            {
                "id": "maha_mrityunjaya_popular",
                "title": "MAHA MRITYUNJAYA MANTRA",
                "stotram_native": "॥ ॐ त्र्यम्बकं यजामहे ॥",
                "music": "popular/maha_mrityunjaya_popular.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "",
                "motion_clips": ["shiva_motion_1.mp4", "shiva_motion_2.mp4"],
                "story_scenes": [
                    "unique/kashi_4_lingam_abhishekam.jpg",
                    "shiva_kailash.jpg",
                    "unique/kashi_3_kalachakra.jpg",
                    "unique/kashi_5_dawn_ghat.jpg",
                ],
                "verses": [
                    ("ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम्", "Om Tryambakam Yajamahe Sugandhim Pushtivardhanam", "We meditate upon the Three-Eyed Shiva who nourishes all life"),
                    ("उर्वारुकमिव बन्धनान्मृत्योर्मुक्षीय माऽमृतात्", "Urvarukamiva Bandhanat Mrityor Mukshiya Mamritat", "Liberate us from fear and sorrow into immortal peace"),
                    ("ॐ नमः शिवाय हरे हर महादेव", "Om Namah Shivaya Hara Hara Mahadeva", "Healing Rudra vibration for strength, clarity & protection"),
                    ("सदा वसन्तं हृदयारविन्दे भवं नमामि", "Sada Vasantam Hridayaravinde Bhavam Namami", "Awakening serene grace within every seeker's heart"),
                ],
            },
            {
                "id": "nirvana_shatkam_popular",
                "title": "CHIDANANDA RUPAH (NIRVANA SHATKAM)",
                "stotram_native": "॥ चिदानन्दरूपः शिवोऽहं शिवोऽहम् ॥",
                "music": "popular/nirvana_shatkam_pd.mp3",
                "audio_start_sec": 16,
                "yt_fallback": "",
                "motion_clips": ["shiva_motion_2.mp4", "shiva_motion_1.mp4"],
                "verses": [
                    ("मनोबुद्ध्यहङ्कारचित्तानि नाहम्", "Mano Buddhyahankara Chittani Naham", "I am neither restless thought nor passing ego"),
                    ("चिदानन्दरूपः शिवोऽहं शिवोऽहम्", "Chidananda Rupah Shivoham Shivoham", "I am pure Consciousness and Bliss — auspicious Shiva within"),
                    ("न मे मृत्युशङ्का न मे जातिभेदः", "Na Me Mrityu Shanka Na Me Jati Bhedah", "Beyond fear of sorrow or division — all is One Spirit"),
                    ("चिदानन्दरूपः शिवोऽहं शिवोऽहम्", "Chidananda Rupah Shivoham Shivoham", "Adi Shankaracharya's supreme hymn of fearless awakening"),
                ],
            },
        ],
    },
    "hanuman": {
        "name": "Lord Hanuman (Bajrangbali)",
        "vara": "MANGALAVARA • LORD HANUMAN",
        "accent": [249, 115, 22, 255],
        "accent_soft": [254, 215, 170, 255],
        "particle_rgb": (255, 185, 95),
        "fallback_art": "hanuman_ji.jpg",
        "songs": [
            {
                "id": "sankatmochan",
                "title": "SANKAT MOCHAN HANUMAN ASHTAK",
                "stotram_native": "॥ सङ्कटमोचन हनुमानाष्टकम् ॥",
                "music": "hanuman_sankatmochan.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "mUbi7EK6fu4",
                "motion_clips": ["hanuman_motion_1.mp4"],
                "verses": [
                    ("बाल समय रवि भक्षि लियो तब", "Bal Samay Ravi Bhakshi Liyo Tab", "As a child You leaped to catch the glowing Sun itself"),
                    ("तीनहुँ लोक भयो अँधियारो", "Teenahun Loka Bhayo Andhiyaro", "Leaving all three worlds in awe before Your boundless strength"),
                    ("को नहिं जानत है जग में कपि", "Ko Nahin Janat Hai Jag Mein Kapi", "Who in this entire universe does not know Your grace"),
                    ("संकटमोचन नाम तिहारो", "Sankat Mochan Naam Tiharo", "Remover of all fear and adversity — Your sacred Name"),
                ],
            },
            {
                "id": "hanuman_chalisa",
                "title": "SRI HANUMAN CHALISA",
                "stotram_native": "॥ श्री हनुमान चालीसा ॥",
                "music": "hanuman_tandav_dance.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "",
                "motion_clips": ["hanuman_motion_1.mp4"],
                "verses": [
                    ("जय हनुमान ज्ञान गुन सागर", "Jaya Hanuman Jnana Guna Sagara", "Victory to Lord Hanuman, ocean of wisdom and supreme virtue"),
                    ("जय कपीस तिहुँ लोक उजागर", "Jaya Kapisa Tihun Loka Ujagara", "Illuminator of all three worlds with fearless radiance"),
                    ("संकट कटे मिटे सब पीरा", "Sankata Kate Mite Sab Peera", "Every crisis and suffering dissolves upon remembering Mahavir"),
                    ("जो सुमिरै हनुमत बलबीरा", "Jo Sumirai Hanumat Balabira", "For all who meditate upon mighty Bajrangbali with pure heart"),
                ],
            },
            {
                "id": "maruti_stotram",
                "title": "BHIMARUPI MAHARUDRA MARUTI",
                "stotram_native": "॥ भीमरूपी महारुद्र मारुती स्तोत्रम् ॥",
                "music": "hanuman_maruti_stotram.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "kK7Mc012FCk",
                "motion_clips": ["hanuman_motion_1.mp4"],
                "verses": [
                    ("भीमरूपी महारुद्रा वज्रहनुमान मारुती", "Bhimarupi Maharudra Vajra Hanuman Maruti", "Mighty Rudra-incarnate whose body shines stronger than diamond"),
                    ("वनारी अंजनीसूता रामदूता प्रभंजना", "Vanari Anjanisuta Ramaduta Prabhanjana", "Son of Anjani and the Wind, devoted messenger of Sri Rama"),
                    ("महाबली प्राणदाता सकळां उठवी बळे", "Mahabali Pranadata Sakalam Uthavi Bale", "Bestower of life-force who uplifts devotees in every trial"),
                    ("भूतप्रेतसमंधादी रोगव्याधी समस्तही", "Bhuta Preta Samandhadi Roga Vyadhi Samastahi", "May all fear, illness, and obstacles flee at Thy remembrance"),
                ],
            },
            {
                "id": "ramayana_bhakti",
                "title": "SRI RAMA & SUNDARKAND CHANT",
                "stotram_native": "॥ श्री राम जय राम जय जय राम ॥",
                "music": "ramayan_5min_musical.mp3",
                "audio_start_sec": 12,
                "yt_fallback": "",
                "motion_clips": ["hanuman_motion_1.mp4"],
                "verses": [
                    ("श्री राम जय राम जय जय राम", "Sri Rama Jaya Rama Jaya Jaya Rama", "Sacred Taraka Mantra chanted eternally in Sri Hanuman's heart"),
                    ("बुद्धिर्बलं यशो धैर्यं निर्भयत्वमरोगता", "Buddhirbalam Yasho Dhairyam Nirbhayatvam Arogata", "Wisdom, strength, courage, fearlessness, and glowing health"),
                    ("अजाड्यं वाक्पटुत्वं च हनुमत्स्मरणाद्भवेत्", "Ajadyam Vakpatutvam cha Hanumat Smaranad Bhavet", "Clarity of mind and speech dawn upon remembering Sri Hanuman"),
                    ("मंगल भवन अमंगल हारी", "Mangala Bhavana Amangala Hari", "Emblem of auspiciousness who removes every sorrow"),
                ],
            },
            {
                "id": "hanuman_chalisa_popular",
                "title": "SHREE HANUMAN CHALISA CHORUS",
                "stotram_native": "॥ पवनतनय संकट हरन ॥",
                "music": "popular/hanuman_chalisa_chorus.mp3",
                "audio_start_sec": 10,
                "yt_fallback": "",
                "motion_clips": ["hanuman_motion_1.mp4"],
                "story_scenes": [
                    "hanuman_ji.jpg",
                    "deepavali_ayodhya_rama_sita.jpg",
                    "hanuman_ji.jpg",
                    "deepavali_deepotsav_diyas.jpg",
                ],
                "verses": [
                    ("बुद्धिहीन तनु जानिके सुमिरौं पवन कुमार", "Buddhihin Tanu Janike Sumiraun Pavan Kumar", "Knowing our human limits, we invoke Son of the Wind for clarity"),
                    ("बल बुद्धि विद्या देहु मोहि हरहु कलेश विकार", "Bal Buddhi Vidya Dehu Mohi Harahu Kalesh Vikar", "Bless us with strength, wisdom, learning & peace of mind"),
                    ("संकट ते हनुमान छुड़ावै मन क्रम बचन ध्यान जो लावै", "Sankat Te Hanuman Chhudavai", "Sri Hanuman protects every sincere seeker across all trials"),
                    ("पवनतनय संकट हरन मंगल मूरति रूप", "Pavan Tanay Sankat Haran Mangal Murti Roop", "Remover of distress, eternally united with Sri Rama & Sita"),
                ],
            },
        ],
    },
    "ganesha": {
        "name": "Lord Ganesha (Vighnaharta)",
        "vara": "BUDHAVARA • LORD GANESHA",
        "accent": [16, 185, 129, 255],
        "accent_soft": [167, 243, 208, 255],
        "particle_rgb": (170, 250, 205),
        "fallback_art": "ganesha_ji.jpg",
        "songs": [
            {
                "id": "ganapati_atharvashirsha",
                "title": "SRI GANAPATI ATHARVASHIRSHA",
                "stotram_native": "॥ श्री गणपति अथर्वशीर्षम् ॥",
                "music": "ganesha_atharvashirsha.mp3",
                "audio_start_sec": 7,
                "yt_fallback": "",
                "motion_clips": ["ganesha_motion_1.mp4", "ganesha_motion_2.mp4"],
                "verses": [
                    ("त्वमेव केवलं कर्तासि त्वमेव केवलं धर्तासि", "Tvameva Kevalam Kartasi Tvameva Kevalam Dhartasi", "You alone are the cosmic Creator and Sustainer of existence"),
                    ("त्वमेव सर्वं खल्विदं ब्रह्मासि", "Tvameva Sarvam Khalvidam Brahmasi", "Verily You alone are the manifest Supreme Brahman"),
                    ("वक्रतुण्ड महाकाय सूर्यकोटि समप्रभ", "Vakratunda Mahakaya Suryakoti Samaprabha", "Curved-trunked Lord radiant with the brilliance of a crore suns"),
                    ("निर्विघ्नं कुरु मे देव सर्वकार्येषु सर्वदा", "Nirvighnam Kuru Me Deva Sarva Karyeshu Sarvada", "Clear all obstacles from every noble undertaking always"),
                ],
            },
            {
                "id": "sukhakarta_dukhaharta",
                "title": "SUKHAKARTA DUKHAHARTA AARTI",
                "stotram_native": "॥ सुखकर्ता दुखहर्ता आरती ॥",
                "music": "ganesha_sukhakarta.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "If8nktZ1hqM",
                "motion_clips": ["ganesha_motion_2.mp4", "ganesha_motion_1.mp4"],
                "verses": [
                    ("सुखकर्ता दुखहर्ता वार्ता विघ्नाची", "Sukhakarta Dukhaharta Varta Vighnachi", "Giver of joy, remover of sorrow and every obstacle"),
                    ("नुरवी पुरवी प्रेम कृपा जयाची", "Nuravi Puravi Prema Kripa Jayachi", "Whose boundless love and grace fills every home completely"),
                    ("लंबोदर पीतांबर फणिवरबंधना", "Lambodara Pitambara Phanivarabandhana", "Robed in auspicious yellow silk, crowned with divine glory"),
                    ("जय देव जय देव जय मंगलमूर्ती", "Jaya Deva Jaya Deva Jaya Mangalamurti", "Victory to the embodiment of auspiciousness — Ganpati Bappa Morya"),
                ],
            },
            {
                "id": "ganesha_pancharatnam",
                "title": "SRI GANESHA PANCHARATNAM",
                "stotram_native": "॥ श्री गणेश पञ्चरत्नम् ॥",
                "music": "ganesha_pancharatnam.mp3",
                "audio_start_sec": 12,
                "yt_fallback": "guZR2_MS5ec",
                "motion_clips": ["ganesha_motion_1.mp4", "ganesha_motion_2.mp4"],
                "verses": [
                    ("मुदाकरात्तमोदकं सदा विमुक्तिसाधकम्", "Mudakaratta Modakam Sada Vimukti Sadhakam", "Holding the sweet Modak with joy, grantor of inner liberation"),
                    ("कलाधरावतंसकं विलासिलोकरक्षकम्", "Kaladharavatamsakam Vilasiloka Rakshakam", "Crowned by the crescent moon, protector of every realm"),
                    ("अनायकैकनायकं विनाशितेभदैत्यकम्", "Anayakaika Nayakam Vinasitebha Daityakam", "Supreme leader of the unguided, vanquisher of darkness"),
                    ("नताशुभाशुनाशकं नमामि तं विनायकम्", "Natashubhashu Nashakam Namami Tam Vinayakam", "Destroyer of inauspiciousness — I bow to Sri Vinayaka"),
                ],
            },
        ],
    },
    "venkateswara": {
        "name": "Lord Venkateswara (Govinda)",
        "vara": "GURUVARA • LORD VENKATESWARA",
        "accent": [251, 191, 36, 255],
        "accent_soft": [254, 240, 138, 255],
        "particle_rgb": (255, 226, 130),
        "fallback_art": "venkateswara_swamy.jpg",
        "songs": [
            {
                "id": "venkateswara_suprabhatam",
                "title": "SRI VENKATESWARA SUPRABHATAM",
                "stotram_native": "॥ श्री वेङ्कटेश्वर सुप्रभातम् ॥",
                "music": "venkateswara_suprabhatam_5min.mp3",
                "yt_fallback": "",
                "motion_clips": ["venkateswara_motion_1.mp4", "venkateswara_motion_2.mp4"],
                "verses": [
                    ("कौसल्या सुप्रजा राम पूर्वा सन्ध्या प्रवर्तते", "Kausalya Supraja Rama Purva Sandhya Pravartate", "Awake, O Lord of Tirumala, cosmic dawn rises over the sacred hills"),
                    ("उत्तिष्ठ नरशार्दूल कर्तव्यं दैवमाह्निकम्", "Uttishtha Narashardula Kartavyam Daivamahnikam", "Arise O Supreme Protector to bless devotees with auspicious order"),
                    ("कमलाकुचचूचुककुङ्कुमतो नियतारुणितातुलनीलतनो", "Kamalakucha Chuchuka Kunkumato", "Lord Srinivasa whose sacred heart bears Goddess Lakshmi's grace"),
                    ("कमलायतलोचन लोकपते विजयी भव वेङ्कटशैलपते", "Kamalayata Lochana Lokapate Vijayi Bhava", "May the Lord of Venkata Hills bestow prosperity upon the world"),
                ],
            },
            {
                "id": "om_namo_venkatesaya",
                "title": "OM NAMO VENKATESAYA CHANT",
                "stotram_native": "॥ ॐ नमो वेङ्कटेशाय ॥",
                "music": "venkateswara_om_namo.mp3",
                "yt_fallback": "SHjQb9nVvRM",
                "motion_clips": ["venkateswara_motion_2.mp4", "venkateswara_motion_1.mp4"],
                "verses": [
                    ("ॐ नमो वेङ्कटेशाय तिरुमल वासाय", "Om Namo Venkatesaya Tirumala Vasaya", "Salutations to Lord Venkateswara dwelling upon Saptagiri hills"),
                    ("श्रीनिवासाय गोविन्दाय नमो नमः", "Srinivasaya Govindaya Namo Namah", "Abode of Goddess Sri, eternal protector Govinda"),
                    ("सप्तगिरि नाथाय सकल वरदाय", "Saptagiri Nathaya Sakala Varadaya", "Lord of the Seven Hills, grantor of every noble blessing"),
                    ("कलिदोष निवारणाय कृष्णाय नमः", "Kalidosha Nivaranaya Krishnaya Namah", "Dispeller of Kaliyuga's shadows — Govinda Govinda"),
                ],
            },
            {
                "id": "govinda_namalu",
                "title": "SRINIVASA GOVINDA NAMALU",
                "stotram_native": "॥ श्री गोविन्द नामालु ॥",
                "music": "venkateswara_govinda_namalu.mp3",
                "yt_fallback": "KQO22EmHZ2U",
                "motion_clips": ["venkateswara_motion_1.mp4", "venkateswara_motion_2.mp4"],
                "verses": [
                    ("श्रीनिवासा गोविन्दा श्री वेङ्कटेशा गोविन्दा", "Srinivasa Govinda Sri Venkatesa Govinda", "Chant the liberating name of Srinivasa Govinda"),
                    ("भक्तवत्सला गोविन्दा भागवतप्रिया गोविन्दा", "Bhaktavatsala Govinda Bhagavatapriya Govinda", "Compassionate toward devotees and beloved of the wise"),
                    ("आनन्दनिलया गोविन्दा अनाथरक्षका गोविन्दा", "Anandanilaya Govinda Anatharakshaka Govinda", "Residing in Ananda Nilayam, refuge for every seeking soul"),
                    ("गोविन्द हरि गोविन्द वेङ्कटरमणा गोविन्दा", "Govinda Hari Govinda Venkataramana Govinda", "Glory to Sri Hari, Lord of the Seven Sacred Hills"),
                ],
            },
            {
                "id": "brahmamokkate_veena",
                "title": "ANNAMAYYA BRAHMAMOKKATE",
                "stotram_native": "॥ బ్రహ్మమొక్కటే పరబ్రహ్మమొక్కటే ॥",
                "music": "brahmamokkate_veena.mp3",
                "yt_fallback": "DsghHxf5FdE",
                "motion_clips": ["krishna_motion_1.mp4", "venkateswara_motion_1.mp4"],
                "verses": [
                    ("బ్రహ్మమొక్కటే పరబ్రహ్మమొక్కటే", "Brahmamokkate Parabrahmamokkate", "The Supreme Reality dwelling in every being is One alone"),
                    ("కందువగు హీనాధికము లిందు లేవు", "Kanduvagu Heenadhikamulindu Levu", "No high or low exists here — Sri Hari is the inner soul of all"),
                    ("అందరికి శ్రీహరే అంతరాత్మ", "Andariki Srihare Antaratma", "One Supreme Lord shines equally inside king and humble worker"),
                    ("అదియు శ్రీ వేంకటేశ్వరుని నామమొక్కటే", "Adiyu Sri Venkateswaruni Namamokkate", "Equally liberating all souls is Sri Venkateswara's sacred Name"),
                ],
            },
            {
                "id": "achyutam_keshavam_guruvara",
                "title": "ACHYUTAM KESHAVAM (POPULAR BHAJAN)",
                "stotram_native": "॥ अच्युतं केशवं कृष्ण दामोदरम् ॥",
                "music": "popular/achyutam_keshavam_popular.mp3",
                "audio_start_sec": 2,
                "yt_fallback": "",
                "motion_clips": ["krishna_motion_1.mp4"],
                "story_scenes": [
                    "unique/krishna_1_cradle.jpg",
                    "unique/krishna_3_kaliya.jpg",
                    "unique/krishna_4_govardhan.jpg",
                    "unique/krishna_6_gita.jpg",
                ],
                "verses": [
                    ("अच्युतं केशवं कृष्ण दामोदरम्", "Achyutam Keshavam Krishna Damodaram", "Infallible Lord Keshava — Supreme refuge of every soul"),
                    ("राम नारायणं जानकी वल्लभम्", "Rama Narayanam Janaki Vallabham", "One Hari appearing as Rama, Narayana & Srinivasa"),
                    ("कौन कहता है भगवान आते नहीं", "Kaun Kehta Hai Bhagavan Aate Nahin", "Lord Krishna always answers when called with pure love"),
                    ("अच्युतं केशवं सत्यभामाधवम्", "Achyutam Keshavam Satyabhamadhavam", "May Sri Hari's flute fill your home with peace & abundance"),
                ],
            },
        ],
    },
    "krishna": {
        "name": "Lord Sri Krishna",
        "vara": "DIVINE FLUTE • SRI KRISHNA",
        "accent": [59, 130, 246, 255],
        "accent_soft": [191, 219, 254, 255],
        "particle_rgb": (175, 220, 255),
        "fallback_art": "krishna_ji.jpg",
        "songs": [
            {
                "id": "achyutam_keshavam_leela",
                "title": "ACHYUTAM KESHAVAM (6 LEELAS)",
                "stotram_native": "॥ अच्युतं केशवं कृष्ण दामोदरम् ॥",
                "music": "popular/achyutam_keshavam_popular.mp3",
                "audio_start_sec": 2,
                "yt_fallback": "",
                "motion_clips": ["krishna_motion_1.mp4"],
                "story_scenes": [
                    "unique/krishna_2_makkhan.jpg",
                    "unique/krishna_3_kaliya.jpg",
                    "unique/krishna_4_govardhan.jpg",
                    "unique/krishna_5_flute.jpg",
                ],
                "verses": [
                    ("अच्युतं केशवं कृष्ण दामोदरम्", "Achyutam Keshavam Krishna Damodaram", "Brindavan's playful Light melting away every earthly sorrow"),
                    ("कौन कहता है भगवान आते नहीं", "Kaun Kehta Hai Bhagavan Aate Nahin", "Dancing over Kaliya & lifting Govardhan to shelter devotees"),
                    ("तुम मीरा के जैसे बुलाते नहीं", "Tum Meera Ke Jaise Bulate Nahin", "Devotion alone wins the presence of the Supreme Creator"),
                    ("माधवं श्रीधरं राधिकाराधितम्", "Madhavam Sridharam Radhikaradhitam", "Adored by Radha & Arjuna — Eternal Light of Kurukshetra"),
                ],
            },
            {
                "id": "krishna_flute",
                "title": "SRI KRISHNA MAHA MANTRA",
                "stotram_native": "॥ ॐ नमो भगवते वासुदेवाय ॥",
                "music": "krishna_divine_flute.mp3",
                "yt_fallback": "",
                "motion_clips": ["krishna_motion_1.mp4"],
                "verses": [
                    ("कस्तूरी तिलकं ललाटपटले वक्षःस्थले कौस्तुभम्", "Kasturi Tilakam Lalata Patale", "With musk tilak on His forehead and radiant Kaustubha gem"),
                    ("वसुदेवसुतं देवं कंसचाणूरमर्दनम्", "Vasudevasutam Devam Kamsa Chanura Mardanam", "Beloved Son of Vasudeva, vanquisher of dark forces"),
                    ("देवकीपरमानन्दं कृष्णं वन्दे जगद्गुरुम्", "Devaki Paramanandam Krishnam Vande Jagadgurum", "Supreme Teacher of the Gita — I bow to Sri Krishna"),
                    ("हरे कृष्ण हरे कृष्ण कृष्ण कृष्ण हरे हरे", "Hare Krishna Hare Krishna Krishna Krishna Hare Hare", "May Vrindavan's sacred flute fill our lives with eternal joy"),
                ],
            },
            {
                "id": "brahmamokkate_krishna",
                "title": "ANNAMAYYA BRAHMAMOKKATE VEENA",
                "stotram_native": "॥ బ్రహ్మమొక్కటే పరబ్రహ్మమొక్కటే ॥",
                "music": "brahmamokkate_veena.mp3",
                "yt_fallback": "",
                "motion_clips": ["krishna_motion_1.mp4"],
                "verses": [
                    ("బ్రహ్మమొక్కటే పరబ్రహ్మమొక్కటే", "Brahmamokkate Parabrahmamokkate", "The Supreme Reality dwelling in every being is One alone"),
                    ("అందరికి శ్రీహరే అంతరాత్మ", "Andariki Srihare Antaratma", "One Inner Spirit illuminates every creature across creation"),
                    ("వరుస పరిమళముపై వాయువునొకటే", "Varusa Parimalamupai Vayuvunokkate", "The same gentle breeze embraces earth and fragrant blossoms alike"),
                    ("కడపటికి శ్రీ వేంకటేశ్వరుని నామమొక్కటే", "Sri Venkateswaruni Namamokkate", "Through devotion and equality we realize the Divine within"),
                ],
            },
        ],
    },
    "durga": {
        "name": "Maa Durga & Mahalakshmi",
        "vara": "SHUKRAVARA • MAA DURGA & LAKSHMI",
        "accent": [244, 114, 182, 255],
        "accent_soft": [251, 207, 232, 255],
        "particle_rgb": (255, 195, 225),
        "fallback_art": "durga_mata.jpg",
        "songs": [
            {
                "id": "mahalakshmi_ashtakam",
                "title": "SRI MAHALAKSHMI ASHTAKAM",
                "stotram_native": "॥ श्री महालक्ष्म्यष्टकम् ॥",
                "music": "durga_mahalakshmi_ashtakam.mp3",
                "audio_start_sec": 10,
                "yt_fallback": "FrUa0ovoZJQ",
                "motion_clips": ["durga_motion_1.mp4"],
                "verses": [
                    ("नमस्तेऽस्तु महामाये श्रीपीठे सुरपूजिते", "Namastestu Mahamaye Sripithe Surapujite", "Salutations to Goddess Mahalakshmi enthroned in sacred radiance"),
                    ("शङ्खचक्रगदाहस्ते महालक्ष्मि नमोऽस्तु ते", "Shankha Chakra Gada Haste Mahalakshmi Namostu Te", "Holding conch, discus, and mace — we bow to Mother of Abundance"),
                    ("सिद्धिबुद्धिप्रदे देवि भुक्तिमुक्तिप्रदायिनि", "Siddhi Buddhi Prade Devi Bhukti Mukti Pradayini", "Bestower of wisdom, prosperity, and ultimate spiritual freedom"),
                    ("सर्वज्ञे सर्ववरदे सर्वदुष्टभयङ्करि", "Sarvajne Sarva Varade Mahalakshmi Namostu Te", "May Goddess Mahalakshmi bless our household with peace & grace"),
                ],
            },
            {
                "id": "aigiri_nandini",
                "title": "MAHISHASURA MARDINI STOTRAM",
                "stotram_native": "॥ श्री महिषासुरमर्दिनी स्तोत्रम् ॥",
                "music": "aigiri_nandini_dance.mp3",
                "audio_start_sec": 15,
                "yt_fallback": "",
                "motion_clips": ["durga_motion_1.mp4"],
                "verses": [
                    ("अयि गिरिनन्दिनि नन्दितमेदिनि विश्वविनोदिनि नन्दिनुते", "Aigiri Nandini Nandita Medini Vishvavinodini Nandinute", "O Daughter of the Mountain, bringer of joy to the entire universe"),
                    ("गिरिवरविन्ध्यशिरोऽधिनिवासिनि विष्णुविलासिनि जिष्णुनुते", "Girivara Vindhya Shirodhini Vasini Vishnuvilasini Jishnunute", "Residing gracefully on Vindhya peaks, worshipped by celestials"),
                    ("भगवति हे शितिकण्ठकुटुम्बिनि भूरिकुटुम्बिनि भूरिकृते", "Bhagavati He Shitikantha Kutumbini", "Supreme Mother whose vast family encompasses all creation"),
                    ("जय जय हे महिषासुरमर्दिनि रम्यकपर्दिनि शैलसुते", "Jaya Jaya He Mahishasura Mardini", "Victory to the fearless Mother Durga — dispeller of all darkness"),
                ],
            },
            {
                "id": "ya_devi_sarvabhuteshu",
                "title": "DEVI SUKTAM (YA DEVI)",
                "stotram_native": "॥ या देवी सर्वभूतेषु ॥",
                "music": "durga_ya_devi.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "rGVjz_bKLT8",
                "motion_clips": ["durga_motion_1.mp4"],
                "verses": [
                    ("या देवी सर्वभूतेषु शक्तिरूपेण संस्थिता", "Ya Devi Sarvabhuteshu Shakti Rupena Samsthita", "To the Divine Mother abiding in all beings as pure Strength"),
                    ("या देवी सर्वभूतेषु लक्ष्मीरूपेण संस्थिता", "Ya Devi Sarvabhuteshu Lakshmi Rupena Samsthita", "Who dwells everywhere as abundance, harmony, and fortune"),
                    ("या देवी सर्वभूतेषु बुद्धिरूपेण संस्थिता", "Ya Devi Sarvabhuteshu Buddhi Rupena Samsthita", "Who shines within every heart as clear discerning wisdom"),
                    ("नमस्तस्यै नमस्तस्यै नमस्तस्यै नमो नमः", "Namastasyai Namastasyai Namastasyai Namo Namah", "Salutations again and again to Adi Parashakti"),
                ],
            },
            {
                "id": "ashtalakshmi_popular",
                "title": "ASHTALAKSHMI STOTRAM (8 FORMS)",
                "stotram_native": "॥ श्री अष्टलक्ष्मी स्तोत्रम् ॥",
                "music": "popular/ashtalakshmi_stotram_popular.mp3",
                "audio_start_sec": 8,
                "yt_fallback": "",
                "motion_clips": ["durga_motion_1.mp4"],
                "story_scenes": [
                    "deepavali_maha_lakshmi.jpg",
                    "deepavali_deepotsav_diyas.jpg",
                    "deepavali_lakshmi_ganesha.jpg",
                    "durga_mata.jpg",
                ],
                "verses": [
                    ("सुमनस वन्दित सुन्दरि माधवि", "Sumanasa Vandita Sundari Madhavi", "Adi & Dhanya Lakshmi: Invoking pure grace & household abundance"),
                    ("अयि खगवाहिनि मोहिनि चक्रिणि", "Ayi Khagavahini Mohini Chakrini", "Dhairya & Gaja Lakshmi: Royal fearlessness & benevolent blessings"),
                    ("जय वरवर्णिनी वैष्णवि भार्गवि", "Jaya Varavarnini Vaishnavi Bhargavi", "Vidya & Vijaya Lakshmi: Illuminating intellect & righteous triumph"),
                    ("जय जय हे मधुसूदन कामिनि", "Jaya Jaya He Madhusudana Kamini", "Dhana Lakshmi: Endless peace & prosperity upon devoted seekers"),
                ],
            },
        ],
    },
    "ayyappa": {
        "name": "Lord Ayyappa (Manikandan)",
        "vara": "SHANIVARA • LORD AYYAPPA",
        "accent": [245, 158, 11, 255],
        "accent_soft": [253, 230, 138, 255],
        "particle_rgb": (255, 210, 120),
        "fallback_art": "ayyappa_swamy.jpg",
        "songs": [
            {
                "id": "ayyappa_suprabhatam",
                "title": "SRI AYYAPPA SUPRABHATAM",
                "stotram_native": "॥ श्री अय्यप्प सुप्रभातम् ॥",
                "music": "ayyappa_suprabhatam.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "pi4dXl2qduM",
                "motion_clips": ["ayyappa_motion_1.mp4", "ayyappa_motion_2.mp4"],
                "verses": [
                    ("उत्तिष्ठोत्तिष्ठ हे स्वामिन् उत्तिष्ठ करुणानिधे", "Uttishtottishtha He Swamin Uttishtha Karunanidhe", "Awake O Ocean of Compassion upon Sabari Malai"),
                    ("पम्पातीर निवासिनं शबरीशं भजाम्यहम्", "Pampatira Nivasinam Shabarisham Bhajamyaham", "Dwelling by sacred Pampa river, bestower of Dharmic strength"),
                    ("शान्तिप्रदं सत्त्वगुणं धर्मशास्तारमाश्रये", "Shantipradam Sattvagunam Dharmashastaram Ashraye", "Grantor of peace and self-mastery — Dharma Shastha"),
                    ("स्वामिये शरणम् अय्यप्पा", "Swamiye Saranam Ayyappa", "Bless all devotees with protection, health, and harmony"),
                ],
            },
            {
                "id": "harivarasanam",
                "title": "SRI HARIVARASANAM",
                "stotram_native": "॥ श्री हरिहरासनम् ॥",
                "music": "harivarasanam_ayyappa_5min.mp3",
                "audio_start_sec": 15,
                "yt_fallback": "",
                "motion_clips": ["ayyappa_motion_2.mp4", "ayyappa_motion_1.mp4"],
                "verses": [
                    ("हरिवरासनं विश्वमोहनम्", "Harivarasanam Vishvamohanam", "Enthroned in Hari's grace, enchanting all the universe"),
                    ("हरिदधीश्वरं आराध्यपादुकम्", "Haridadhishvaram Aradhyapadukam", "Worshipped by Devas at the sacred Eighteen Steps"),
                    ("अरिविमर्दनं नित्यनर्तनम्", "Arivimardanam Nityanartanam", "Vanquisher of inner ego, eternal serene dancer of Dharma"),
                    ("हरिहरात्मजं देवमाश्रये", "Hariharatmajam Devamashraye", "I take complete refuge in Lord Ayyappa, Son of Hari & Hara"),
                ],
            },
            {
                "id": "swamiye_saranam",
                "title": "SWAMIYE SARANAM AYYAPPA",
                "stotram_native": "॥ स्वामिये शरणम्यप्पा ॥",
                "music": "swamiye_saranam_ayyappa_5min.mp3",
                "audio_start_sec": 18,
                "yt_fallback": "",
                "motion_clips": ["ayyappa_motion_1.mp4", "ayyappa_motion_2.mp4"],
                "verses": [
                    ("स्वामिये शरणम् अय्यप्पा", "Swamiye Saranam Ayyappa", "O Lord Ayyappa of Sabarimala, Thou art our sole refuge"),
                    ("कलिदोष निवारण शबरीगिरीशा", "Kalidosha Nivarana Shabarigirisha", "Dispeller of trials, shining atop sacred Sabari hills"),
                    ("भक्तजन रक्षक मणिकण्ठ देवा", "Bhaktajana Rakshaka Manikanta Deva", "Protector of disciplined seekers, beloved Manikanda"),
                    ("शरणम् शरणम् अय्यप्पा स्वामी", "Saranam Saranam Ayyappa Swami", "Lead us forward with courage, purity, and inner stillness"),
                ],
            },
            {
                "id": "pallikkattu_veeramani",
                "title": "PALLIKKATTU SABARIMALAIKKU (CLASSICAL)",
                "stotram_native": "॥ पल्लिक्कट्टु शबरीमलैक्कु ॥",
                "music": "swamiye_saranam_ayyappa_veeramani.mp3",
                "audio_start_sec": 15,
                "yt_fallback": "",
                "motion_clips": ["ayyappa_motion_2.mp4", "ayyappa_motion_1.mp4"],
                "verses": [
                    ("स्वामिये शरणम् अय्यप्पा", "Pallikkattu Sabarimalaikku", "Sacred Sabarimala pilgrimage of humility, discipline & brotherhood"),
                    ("कल्लुम् मुल्लुम् कालुक्कु मेत्थै", "Kallum Mullum Kalukku Metthai", "Faith turns every stone and thorn along Dharma's mountain path soft"),
                    ("नेय्यभिषेकम् स्वामिक्के", "Neyyabhishekam Swamikke", "Offering pure inner devotion atop the sacred Eighteen Steps"),
                    ("स्वामिये शरणम् अय्यप्पा", "Swamiye Saranam Ayyappa", "May Lord Dharmashastha protect all pilgrims with strength and peace"),
                ],
            },
        ],
    },
    "surya": {
        "name": "Bhagavan Surya Narayana",
        "vara": "RAVIVARA • BHAGAVAN SURYA",
        "accent": [245, 158, 11, 255],
        "accent_soft": [254, 240, 138, 255],
        "particle_rgb": (255, 215, 115),
        "fallback_art": "surya_bhagavan.jpg",
        "songs": [
            {
                "id": "surya_gayatri",
                "title": "SRI SURYA GAYATRI MANTRA",
                "stotram_native": "॥ श्री सूर्य गायत्री मन्त्रः ॥",
                "music": "surya_gayatri_sunrise.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "1rka7b5NMMA",
                "motion_clips": ["surya_motion_1.mp4"],
                "verses": [
                    ("ॐ भूर्भुवः स्वः तत्सवितुर्वरेण्यम्", "Om Bhur Bhuvah Svah Tat Savitur Varenyam", "We meditate upon the supreme spiritual splendor of Savitur"),
                    ("भर्गो देवस्य धीमहि धियो यो नः प्रचोदयात्", "Bhargo Devasya Dhimahi Dhiyo Yo Nah Prachodayat", "May That Cosmic Sun illuminate and inspire our intellect"),
                    ("ॐ भास्कराय विद्महे महाद्युतिकराय धीमहि", "Om Bhaskaraya Vidmahe Mahadyutikaraya Dhimahi", "Seeking the boundless golden brilliance of Aditya"),
                    ("तन्नो आदित्यः प्रचोदयात्", "Tanno Adityah Prachodayat", "Awaken inner clarity, energy, and auspiciousness every dawn"),
                ],
            },
            {
                "id": "aditya_hrudayam",
                "title": "SRI ADITYA HRUDAYAM STOTRAM",
                "stotram_native": "॥ श्री आदित्यहृदय स्तोत्रम् ॥",
                "music": "aditya_hrudayam.mp3",
                "audio_start_sec": 20,
                "yt_fallback": "",
                "motion_clips": ["surya_motion_1.mp4"],
                "verses": [
                    ("आदित्यहृदयं पुण्यं सर्वशत्रुविनाशनम्", "Aditya Hrudayam Punyam Sarva Shatru Vinashanam", "Sacred hymn illuminating the Sun of invincible vitality"),
                    ("जयावहं जपेन्नित्यमक्षय्यं परमं शिवम्", "Jayavaham Japen Nityam Akshayyam Paramam Shivam", "Chanted daily to conquer doubt and awaken fearless triumph"),
                    ("रश्मिमन्तं समुद्यन्तं देवासुरनमस्कृतम्", "Rashmimantam Samudyantam Devasura Namaskrutam", "Rising radiant across cosmic horizons, revered by all realms"),
                    ("नमः सवित्रे जगदेकचक्षुषे", "Namah Savitre Jagadeka Chakshushe", "Salutations to Surya Narayana, eternal Eye of the Universe"),
                ],
            },
            {
                "id": "surya_ashtakam",
                "title": "SRI SURYA ASHTAKAM",
                "stotram_native": "॥ श्री सूर्याष्टकम् ॥",
                "music": "surya_ashtakam.mp3",
                "audio_start_sec": 0,
                "yt_fallback": "Aqj_43BYhOc",
                "motion_clips": ["surya_motion_1.mp4"],
                "verses": [
                    ("आदिदेव नमस्तुभ्यं प्रसीद मम भास्कर", "Adideva Namastubhyam Prasida Mama Bhaskara", "O Primal Light Bhaskara, shine grace upon our lives"),
                    ("दिवाकर नमस्तुभ्यं प्रभाकर नमोऽस्तु ते", "Divakara Namastubhyam Prabhakara Namostu Te", "Maker of day and boundless brilliance, salutations to Thee"),
                    ("सप्ताश्वरथमारूढं प्रचण्डं कश्यपात्मजम्", "Saptashva Ratha Marudham Prachandam Kashyapatmajam", "Riding the golden chariot drawn by seven cosmic horses"),
                    ("लोहितं सर्वलोकैकचक्षुः सूर्य नमोऽस्तु ते", "Sarva Lokaika Chakshuh Surya Namostu Te", "Bestower of clear vision, vitality, and radiant health"),
                ],
            },
        ],
    },
}


def select_song_for_deity(
    deity_key: str,
    target_date: datetime.date,
    song_index: int | None = None,
    slot: str = "auto",
) -> tuple[dict[str, Any], dict[str, Any], int]:
    """Deterministically rotate songs across weekly occurrences & morning/evening slots so every run plays a fresh version."""
    cfg = DEITY_CATALOG.get(deity_key.lower(), DEITY_CATALOG["shiva"])
    songs = cfg["songs"]
    n = len(songs)
    if song_index is not None:
        idx = int(song_index) % n
        return cfg, songs[idx], idx

    # Choose coprime step so every week plays a fresh AM song (never echoing last week's PM song either) while AM != PM daily
    occ = target_date.toordinal() if deity_key.lower() == "krishna" else (target_date.toordinal() // 7)
    step = 1 if n <= 2 else (2 if n % 2 == 1 else 3)
    morning_idx = (occ * step) % n
    slot_norm = (slot or "auto").lower()
    if slot_norm == "auto":
        ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
        slot_norm = "morning" if ist_now.hour < 14 else "evening"

    if slot_norm == "evening" and n > 1:
        idx = (morning_idx + 1) % n
    elif slot_norm == "afternoon" and n > 2:
        idx = (morning_idx + 2) % n
    elif slot_norm == "afternoon" and n > 1:
        idx = (morning_idx + 1) % n
    else:
        idx = morning_idx
    return cfg, songs[idx], idx


def _probe_audio_duration(ffmpeg_exe: str, mp3_path: str) -> float:
    try:
        r = subprocess.run([ffmpeg_exe, "-i", mp3_path], capture_output=True, text=True, check=False)
        for line in r.stderr.splitlines():
            if "Duration:" in line:
                hms = line.split("Duration:")[1].split(",")[0].strip()
                parts = hms.split(":")
                if len(parts) == 3:
                    return float(parts[0]) * 3600.0 + float(parts[1]) * 60.0 + float(parts[2])
    except Exception:
        pass
    return 0.0


def _ensure_music_file(song: dict[str, Any], ffmpeg_exe: str, out_wav: str, duration: float) -> str:
    audio_dir = os.path.join(BASE_DIR, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    mp3_path = os.path.join(audio_dir, song["music"])

    if not os.path.exists(mp3_path) or os.path.getsize(mp3_path) < 50_000:
        yt_id = song.get("yt_fallback", "")
        if yt_id:
            print(f"[AUDIO] Fetching missing track from YT ({yt_id}) -> {song['music']}...")
            raw_m4a = mp3_path + ".tmp.m4a"
            subprocess.run(
                [sys.executable, "-m", "yt_dlp", "--no-warnings", "--ffmpeg-location", ffmpeg_exe,
                 "-f", "ba[ext=m4a]/ba/best", "--download-sections", "*00:10-01:40", "-o", raw_m4a,
                 f"https://www.youtube.com/watch?v={yt_id}"],
                check=False,
            )
            if os.path.exists(raw_m4a):
                subprocess.run(
                    [ffmpeg_exe, "-y", "-i", raw_m4a, "-t", "90", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
                     "-c:a", "libmp3lame", "-b:a", "160k", "-ar", "44100", "-ac", "2", mp3_path],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
                )
                try:
                    os.remove(raw_m4a)
                except Exception:
                    pass

    if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 20_000:
        start_sec = float(song.get("audio_start_sec") or 0.0)
        src_dur = _probe_audio_duration(ffmpeg_exe, mp3_path)
        af_chain = f"afade=t=in:ss=0:d=1.2,afade=t=out:st={max(1.0, duration - 2.2)}:d=2.2,loudnorm=I=-14:TP=-1.5:LRA=10"
        if start_sec > 0 and src_dur >= start_sec + duration + 1.0:
            # Start directly at the curated musical hook/verse without repeating silence
            subprocess.run(
                [
                    ffmpeg_exe, "-y", "-ss", f"{start_sec:.2f}", "-i", mp3_path,
                    "-t", str(duration), "-af", af_chain,
                    "-ar", "44100", "-ac", "2", out_wav,
                ],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
            )
        else:
            subprocess.run(
                [
                    ffmpeg_exe, "-y", "-stream_loop", "-1", "-i", mp3_path,
                    "-t", str(duration), "-af", af_chain,
                    "-ar", "44100", "-ac", "2", out_wav,
                ],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
            )
        return out_wav

    print("[AUDIO] Fallback: synthesizing 432Hz sacred drone bed...")
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-f", "lavfi", "-i", f"sine=frequency=432:duration={duration}",
            "-af", f"afade=t=in:ss=0:d=1.5,afade=t=out:st={max(1.0, duration - 2.0)}:d=2.0,volume=0.25",
            "-ar", "44100", "-ac", "2", out_wav,
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    return out_wav


class SeamlessVideoLooper:
    """Streams ALL ai_clips/ with smooth crossfade looping, plus multi-scene Ken Burns story scenes when provided."""

    def __init__(self, clip_paths: list[str], fallback_art: str, W: int, H: int, story_scenes: list[str] | None = None):
        self.W = W
        self.H = H
        self.frames: list[np.ndarray] = []
        self.scene_rgbs: list[np.ndarray] = []

        if story_scenes:
            for sp in story_scenes:
                if os.path.exists(sp) and os.path.getsize(sp) > 10_000:
                    im = Image.open(sp).convert("RGB")
                    # Fit-crop gracefully so 16:9 paintings frame subjects cleanly inside 9:16 or 16:9 without distortion
                    iw, ih = im.size
                    target_ar = W / float(H)
                    src_ar = iw / float(ih)
                    if src_ar > target_ar:
                        new_w = int(ih * target_ar)
                        x0 = max(0, (iw - new_w) // 2)
                        im = im.crop((x0, 0, x0 + new_w, ih))
                    elif src_ar < target_ar:
                        new_h = int(iw / target_ar)
                        y0 = max(0, (ih - new_h) // 4)
                        im = im.crop((0, y0, iw, y0 + new_h))
                    oversample = im.resize((int(W * 1.10), int(H * 1.10)), Image.Resampling.LANCZOS)
                    self.scene_rgbs.append(np.array(oversample))
            if self.scene_rgbs:
                print(f"[MOTION] Loaded {len(self.scene_rgbs)} unique multi-scene paintings for synced story transitions!")

        valid_paths = [p for p in clip_paths if os.path.exists(p) and os.path.getsize(p) > 50_000]
        if valid_paths and not self.scene_rgbs:
            raw_frames: list[np.ndarray] = []
            max_per_clip = max(180, 560 // len(valid_paths))
            for valid_path in valid_paths:
                cap = cv2.VideoCapture(valid_path)
                clip_frames: list[np.ndarray] = []
                while len(clip_frames) < max_per_clip:
                    ok, bgr = cap.read()
                    if not ok:
                        break
                    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                    ch, cw = rgb.shape[:2]
                    target_ar = W / float(H)
                    src_ar = cw / float(ch)
                    if src_ar > target_ar:
                        crop_w = int(ch * target_ar)
                        x0 = (cw - crop_w) // 2
                        rgb = rgb[:, x0:x0 + crop_w]
                    elif src_ar < target_ar:
                        crop_h = int(cw / target_ar)
                        y0 = max(0, (ch - crop_h) // 4)
                        rgb = rgb[y0:y0 + crop_h, :]
                    clip_frames.append(cv2.resize(rgb, (W, H), interpolation=cv2.INTER_CUBIC))
                cap.release()
                if len(clip_frames) > 20 and raw_frames:
                    # Crossfade 8 frames smoothly when stitching distinct motion clips
                    cf_n = 8
                    for i in range(cf_n):
                        al = (i + 1) / float(cf_n + 1)
                        raw_frames[-cf_n + i] = cv2.addWeighted(raw_frames[-cf_n + i], 1.0 - al, clip_frames[i], al, 0.0)
                    raw_frames.extend(clip_frames[cf_n:])
                else:
                    raw_frames.extend(clip_frames)

            if len(raw_frames) > 24:
                blend_n = min(12, len(raw_frames) // 4)
                head = [f.copy() for f in raw_frames[:blend_n]]
                tail = raw_frames[-blend_n:]
                trimmed = raw_frames[:-blend_n]
                for i in range(blend_n):
                    alpha = (i + 1) / float(blend_n + 1)
                    trimmed[i] = cv2.addWeighted(tail[i], 1.0 - alpha, head[i], alpha, 0.0)
                self.frames = trimmed
                print(f"[MOTION] Stitched {len(valid_paths)} humanoid clip(s) cleanly ({len(self.frames)} loop frames)")

        self.fallback_rgb: np.ndarray | None = None
        if not self.frames and not self.scene_rgbs:
            im = Image.open(fallback_art).convert("RGB") if os.path.exists(fallback_art) else Image.new("RGB", (W, H), (22, 16, 40))
            self.fallback_rgb = np.array(im.resize((W, H), Image.Resampling.LANCZOS))
            print(f"[MOTION] Using animated Ken Burns fallback: {os.path.basename(fallback_art)}")

    def get_frame(self, idx: int, t: float, v_idx: int = 0) -> Image.Image:
        if self.scene_rgbs:
            arr = self.scene_rgbs[v_idx % len(self.scene_rgbs)]
            sh, sw = arr.shape[:2]
            phase = ((t % 15.0) / 15.0)
            zoom = 1.0 + 0.07 * math.sin(phase * math.pi)
            vw = int(sw / zoom)
            vh = int(sh / zoom)
            if v_idx % 2 == 0:
                x0 = int((sw - vw) * (0.2 + 0.6 * phase))
            else:
                x0 = int((sw - vw) * (0.8 - 0.6 * phase))
            y0 = max(0, min(sh - vh, (sh - vh) // 2))
            crop = arr[y0:y0 + vh, max(0, min(sw - vw, x0)):max(0, min(sw - vw, x0)) + vw]
            im = Image.fromarray(crop).resize((self.W, self.H), Image.Resampling.BILINEAR)
            return im.convert("RGBA")
        if self.frames:
            arr = self.frames[idx % len(self.frames)]
            return Image.fromarray(arr).convert("RGBA")
        zoom = 1.0 + 0.06 * math.sin(t * 0.45) ** 2
        zw, zh = int(self.W * zoom), int(self.H * zoom)
        base = Image.fromarray(self.fallback_rgb).resize((zw, zh), Image.Resampling.BILINEAR)
        x0 = (zw - self.W) // 2
        y0 = (zh - self.H) // 2
        return base.crop((x0, y0, x0 + self.W, y0 + self.H)).convert("RGBA")


def _build_ui_overlays(
    cfg: dict[str, Any],
    song: dict[str, Any],
    W: int,
    H: int,
    tmp_dir: str,
    slot: str = "auto",
) -> list[Image.Image]:
    """
    Render clean non-overlapping header + synced 4-verse floating cards via OpenType DirectWrite.
    """
    slot_tag = ""
    if (slot or "").lower() == "morning":
        slot_tag = " • MORNING DARSHAN"
    elif (slot or "").lower() == "evening":
        slot_tag = " • SANDHYA DARSHAN"
    elif (slot or "").lower() == "afternoon":
        slot_tag = " • AFTERNOON"
    vara_label = f"{cfg['vara']}{slot_tag}"
    acc = cfg["accent"]
    acc_soft = cfg["accent_soft"]
    white = [248, 250, 255, 255]
    muted = [205, 215, 235, 255]
    glass = [10, 14, 28, 188]
    glass_header = [8, 12, 24, 196]

    verses = song["verses"]
    layers: list[dict[str, Any]] = []
    is_shorts = H > W

    for v_idx, (native_line, translit_line, meaning_line) in enumerate(verses):
        dots: list[dict[str, Any]] = []
        if is_shorts:
            for k in range(len(verses)):
                dots.append({
                    "cx": 495 + k * 30,
                    "cy": 1480,
                    "rx": 7 if k == v_idx else 4.5,
                    "ry": 7 if k == v_idx else 4.5,
                    "fill": acc if k == v_idx else [150, 165, 190, 145],
                })
            layers.append({
                "rects": [
                    # Single unified top header banner (zero badge collisions!)
                    {"x": 42, "y": 44, "w": W - 84, "h": 134, "radius": 24, "fill": glass_header, "stroke": acc, "stroke_w": 2.0},
                    # Bottom verse glass pill leaving center full-screen humanoid motion completely clear!
                    {"x": 42, "y": 1448, "w": W - 84, "h": 318, "radius": 28, "fill": glass, "stroke": acc, "stroke_w": 2.0},
                    # Crisp footer CTA inside safe margin (never clipped!)
                    {"x": 64, "y": 1790, "w": W - 128, "h": 72, "radius": 20, "fill": [8, 12, 24, 215], "stroke": acc, "stroke_w": 1.6},
                ],
                "circles": dots,
                "lines": [
                    {"x1": 90, "y1": 94, "x2": W - 90, "y2": 94, "w": 1.0, "color": [255, 255, 255, 48]},
                ],
                "texts": [
                    {"text": vara_label, "script": "ui", "bold": True, "size": 19, "color": acc_soft, "x": 72, "y": 58, "align": "left"},
                    {"text": "DIVYAMANGALAM.COM", "script": "ui", "bold": True, "size": 19, "color": acc, "x": W - 72, "y": 58, "align": "right"},
                    {"text": song["stotram_native"], "script": "indic", "bold": True, "size": 36, "color": [255, 236, 158, 255], "x": 58, "y": 106, "max_w": W - 116, "align": "center"},
                    {"text": native_line, "script": "indic", "bold": True, "size": 36, "color": [255, 240, 175, 255], "x": 68, "y": 1506, "max_w": W - 136, "align": "center"},
                    {"text": translit_line, "script": "ui", "bold": True, "size": 25, "color": white, "x": 68, "y": 1612, "max_w": W - 136, "align": "center"},
                    {"text": meaning_line, "script": "ui", "bold": False, "size": 22, "color": muted, "x": 76, "y": 1662, "max_w": W - 152, "align": "center"},
                    {"text": f"{song['title']}   •   DIVYAMANGALAM.COM", "script": "ui", "bold": True, "size": 21, "color": acc_soft, "x": 64, "y": 1826, "max_w": W - 128, "align": "center", "valign": "middle"},
                ],
            })
        else:
            # 1920x1080 Widescreen layout
            for k in range(len(verses)):
                dots.append({
                    "cx": W // 2 - 45 + k * 30,
                    "cy": 844,
                    "rx": 6 if k == v_idx else 4,
                    "ry": 6 if k == v_idx else 4,
                    "fill": acc if k == v_idx else [150, 165, 190, 145],
                })
            layers.append({
                "rects": [
                    {"x": 48, "y": 32, "w": 430, "h": 48, "radius": 14, "fill": glass_header, "stroke": acc, "stroke_w": 1.6},
                    {"x": W - 448, "y": 32, "w": 400, "h": 48, "radius": 14, "fill": glass_header, "stroke": acc, "stroke_w": 1.6},
                    {"x": 180, "y": 822, "w": W - 360, "h": 216, "radius": 24, "fill": glass, "stroke": acc, "stroke_w": 2.0},
                ],
                "circles": dots,
                "lines": [],
                "texts": [
                    {"text": vara_label, "script": "ui", "bold": True, "size": 19, "color": acc_soft, "x": 48, "y": 56, "max_w": 430, "align": "center", "valign": "middle"},
                    {"text": f"{song['title']}  •  DIVYAMANGALAM.COM", "script": "ui", "bold": True, "size": 17, "color": acc_soft, "x": W - 448, "y": 56, "max_w": 400, "align": "center", "valign": "middle"},
                    {"text": native_line, "script": "indic", "bold": True, "size": 38, "color": [255, 240, 175, 255], "x": 200, "y": 866, "max_w": W - 400, "align": "center"},
                    {"text": translit_line, "script": "ui", "bold": True, "size": 24, "color": white, "x": 200, "y": 932, "max_w": W - 400, "align": "center"},
                    {"text": meaning_line, "script": "ui", "bold": False, "size": 21, "color": muted, "x": 200, "y": 974, "max_w": W - 400, "align": "center"},
                ],
            })

    return _uch.render_rgba_layers(layers, W, H, os.path.join(tmp_dir, "wpf_deity"))


def render_deity_motion_video(
    deity_key: str,
    mode: str = "shorts",
    duration: float = 60.0,
    out_mp4: str | None = None,
    target_date_str: str | None = None,
    song_index: int | None = None,
    slot: str = "auto",
) -> dict[str, Any]:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    if target_date_str:
        target_date = datetime.date.fromisoformat(target_date_str)
    else:
        ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
        target_date = ist_now.date()

    deity_key = deity_key.lower()
    cfg, song, picked_idx = select_song_for_deity(deity_key, target_date, song_index, slot=slot)

    W, H = (1080, 1920) if mode == "shorts" else (1920, 1080)
    FPS = 24
    TOTAL_FRAMES = int(FPS * duration)

    if not out_mp4:
        out_mp4 = os.path.join(BASE_DIR, "images", f"daily_{deity_key}_motion_{mode}.mp4")
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)

    clip_paths = [os.path.join(BASE_DIR, "ai_clips", c) for c in song["motion_clips"]]
    fallback_art = os.path.join(BASE_DIR, "images", cfg["fallback_art"])

    print("=" * 68)
    print(f"[DEITY MOTION ENGINE] {cfg['name']} | Mode: {mode} ({W}x{H}) | Slot: {slot}")
    print(f"[SELECTED SONG #{picked_idx}] {song['title']} ({song['music']} @ {song.get('audio_start_sec', 0)}s)")
    print(f"[HUMANOID CLIPS] {song['motion_clips']}")
    print("=" * 68)

    with tempfile.TemporaryDirectory() as tmp_dir:
        temp_audio = os.path.join(tmp_dir, "audio.wav")
        temp_video = os.path.join(tmp_dir, "video_only.mp4")

        story_paths = [os.path.join(BASE_DIR, "images", s) for s in song.get("story_scenes", [])]
        _ensure_music_file(song, ffmpeg_exe, temp_audio, duration)
        looper = SeamlessVideoLooper(clip_paths, fallback_art, W, H, story_scenes=story_paths)
        verse_layers = _build_ui_overlays(cfg, song, W, H, tmp_dir, slot=slot)

        # Delicate vignette shading top & bottom so overlay cards pop naturally
        vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        vd = ImageDraw.Draw(vig, "RGBA")
        for y in range(210):
            al = int(125 * (1.0 - y / 210.0))
            vd.line([(0, y), (W, y)], fill=(4, 6, 14, al))
        bot_band = 520 if H > W else 280
        for i in range(bot_band):
            y = H - 1 - i
            al = int(145 * (1.0 - i / float(bot_band)))
            vd.line([(0, y), (W, y)], fill=(4, 6, 14, al))

        # Golden ambient temple particles
        rng = np.random.default_rng(abs(hash(f"{deity_key}_{picked_idx}")) % 99999)
        n_pts = 28
        px0 = rng.uniform(30, W - 30, n_pts)
        py0 = rng.uniform(160, H - 120, n_pts)
        pspd = rng.uniform(18.0, 42.0, n_pts)
        prad = rng.uniform(2.0, 5.0, n_pts)
        pr, pg, pb = cfg["particle_rgb"]

        v_enc = detect_best_video_encoder(ffmpeg_exe)
        if "h264_nvenc" in v_enc:
            v_enc = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "24", "-maxrate", "4200k", "-bufsize", "8400k"]
        else:
            v_enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "4200k", "-bufsize", "8400k"]
        ff_cmd = [
            ffmpeg_exe, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-", "-an", *v_enc, "-pix_fmt", "yuv420p", "-movflags", "+faststart", temp_video,
        ]
        proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        verse_span = duration / float(len(verse_layers))
        for idx in range(TOTAL_FRAMES):
            t = idx / float(FPS)
            v_idx = min(len(verse_layers) - 1, int(t / verse_span))

            frame = looper.get_frame(idx, t, v_idx)
            frame = Image.alpha_composite(frame, vig)

            fd = ImageDraw.Draw(frame, "RGBA")
            for pi in range(n_pts):
                py = (py0[pi] - t * pspd[pi]) % (H - 180) + 120
                px = px0[pi] + math.sin(t * 1.6 + pi) * 14.0
                al = int(95 + 75 * math.sin(t * 2.8 + pi))
                r = prad[pi]
                fd.ellipse([px - r, py - r, px + r, py + r], fill=(pr, pg, pb, max(25, al)))

            frame = Image.alpha_composite(frame, verse_layers[v_idx])
            proc.stdin.write(frame.convert("RGB").tobytes())

        proc.stdin.close()
        stderr_txt = proc.stderr.read().decode("utf-8", errors="ignore")
        if proc.wait() != 0:
            raise RuntimeError(f"FFmpeg encode failed:\n{stderr_txt[-800:]}")

        print("[MUXING] Combining Humanoid Motion & Devotional Song Audio...")
        subprocess.run(
            [
                ffmpeg_exe, "-y",
                "-i", temp_video, "-i", temp_audio,
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", out_mp4,
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    meta = {
        "deity_key": deity_key,
        "deity_name": cfg["name"],
        "date_str": target_date.isoformat(),
        "slot": slot,
        "song_index": picked_idx,
        "song_id": song["id"],
        "song_title": song["title"],
        "stotram_native": song["stotram_native"],
        "music_file": song["music"],
        "audio_start_sec": song.get("audio_start_sec", 0),
        "motion_clips": song["motion_clips"],
        "output_mp4": out_mp4,
        "size_mb": round(os.path.getsize(out_mp4) / 1e6, 2),
    }
    sidecar = os.path.splitext(out_mp4)[0] + ".json"
    with open(sidecar, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(f"[SUCCESS] Saved {out_mp4} ({meta['size_mb']:.2f} MB) | Song: {song['title']}")
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Divya Mangalam Multi-Song Humanoid Motion Video Generator")
    parser.add_argument("--deity", required=True, help="shiva|hanuman|ganesha|venkateswara|krishna|durga|ayyappa|surya")
    parser.add_argument("--mode", default="shorts", choices=["shorts", "landscape"])
    parser.add_argument("--duration", type=float, default=60.0)
    parser.add_argument("--date", type=str, default=None, help="Target date YYYY-MM-DD for song rotation")
    parser.add_argument("--song-index", type=int, default=None, help="Explicit 0-based song index override")
    parser.add_argument("--slot", default="auto", choices=["auto", "morning", "afternoon", "evening"], help="Daily time slot for distinct song selection")
    parser.add_argument("--out", type=str, default=None, help="Output MP4 path")
    args = parser.parse_args()

    render_deity_motion_video(
        deity_key=args.deity,
        mode=args.mode,
        duration=args.duration,
        out_mp4=args.out,
        target_date_str=args.date,
        song_index=args.song_index,
        slot=args.slot,
    )
