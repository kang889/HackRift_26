import type { Language } from "./types.ts";

// Short interface text added with the Figma screens. DRAFT translations: they
// are interface wording only (the patient still confirms every answer in the
// reviewed flow) but need a fluent speaker's review before real use.
export type ShellCopy = {
  meetBubble: string;
  meetTitle: string;
  meetPoints: [title: string, body: string][];
  meetNote: string;
  next: string;
  changeLanguage: string;
  ask: string;
  generate: string;
  yes: Record<"past_medical_history" | "medications" | "allergies", string>;
  yesSub: string;
  none: string;
  noneSub: string;
  unsure: string;
  unsureSub: string;
};

const en: ShellCopy = {
  meetBubble: "I'll guide you, one step at a time.",
  meetTitle: "Meet Lantern",
  meetPoints: [
    ["Tap or speak in your language", "Answer using voice or touch."],
    [
      "Share problem, medicines & allergies",
      "Share what you know while waiting for the ambulance.",
    ],
    [
      "Show the English summary to paramedics",
      "The crew can read your answers in English.",
    ],
  ],
  meetNote: "If you don't know an answer, choose “Not Sure” where available.",
  next: "Continue",
  changeLanguage: "← Change language",
  ask: "Ask Lantern",
  generate: "Generate summary →",
  yes: {
    past_medical_history: "Yes, has medical conditions",
    medications: "Yes, taking medicines",
    allergies: "Yes, has allergies",
  },
  yesSub: "Add details to the handoff",
  none: "Confirmed None",
  noneSub: "You know the patient has none",
  unsure: "Not Sure / Don't Know",
  unsureSub: "You cannot confirm this right now",
};

const zh: ShellCopy = {
  meetBubble: "我会一步一步陪您完成。",
  meetTitle: "认识 Lantern",
  meetPoints: [
    ["用您的语言点按或说话", "用语音或触摸来回答。"],
    ["说明问题、药物和过敏情况", "在等待救护车时，告诉我们您知道的情况。"],
    ["向急救人员出示英文摘要", "急救人员可以用英文阅读您的回答。"],
  ],
  meetNote: "如果您不知道答案，请在有“不确定”选项时选择它。",
  next: "继续",
  changeLanguage: "← 更换语言",
  ask: "询问 Lantern",
  generate: "生成摘要 →",
  yes: {
    past_medical_history: "是，有疾病",
    medications: "是，正在服药",
    allergies: "是，有过敏",
  },
  yesSub: "将详情加入交接内容",
  none: "确认没有",
  noneSub: "您确定患者没有",
  unsure: "不确定 / 不知道",
  unsureSub: "您目前无法确认",
};

const ms: ShellCopy = {
  meetBubble: "Saya akan membimbing anda, satu langkah demi satu langkah.",
  meetTitle: "Kenali Lantern",
  meetPoints: [
    [
      "Ketik atau cakap dalam bahasa anda",
      "Jawab menggunakan suara atau sentuhan.",
    ],
    [
      "Kongsi masalah, ubat dan alahan",
      "Kongsi apa yang anda tahu sementara menunggu ambulans.",
    ],
    [
      "Tunjukkan ringkasan Inggeris kepada paramedik",
      "Krew boleh membaca jawapan anda dalam bahasa Inggeris.",
    ],
  ],
  meetNote: "Jika anda tidak tahu jawapannya, pilih “Tidak pasti” jika ada.",
  next: "Teruskan",
  changeLanguage: "← Tukar bahasa",
  ask: "Tanya Lantern",
  generate: "Hasilkan ringkasan →",
  yes: {
    past_medical_history: "Ya, ada penyakit sedia ada",
    medications: "Ya, mengambil ubat",
    allergies: "Ya, ada alahan",
  },
  yesSub: "Tambah butiran pada serahan",
  none: "Disahkan tiada",
  noneSub: "Anda tahu pesakit tiada",
  unsure: "Tidak pasti / Tidak tahu",
  unsureSub: "Anda tidak dapat mengesahkannya sekarang",
};

const ta: ShellCopy = {
  meetBubble: "நான் உங்களை ஒவ்வொரு படியாக வழிநடத்துவேன்.",
  meetTitle: "Lantern-ஐ சந்தியுங்கள்",
  meetPoints: [
    ["உங்கள் மொழியில் தட்டவும் அல்லது பேசவும்", "குரல் அல்லது தொடுதல் மூலம் பதிலளிக்கவும்."],
    [
      "பிரச்சினை, மருந்துகள், ஒவ்வாமைகளைப் பகிருங்கள்",
      "ஆம்புலன்ஸுக்காகக் காத்திருக்கும்போது உங்களுக்குத் தெரிந்ததைப் பகிருங்கள்.",
    ],
    [
      "ஆங்கிலச் சுருக்கத்தை மருத்துவ உதவியாளர்களிடம் காட்டுங்கள்",
      "குழுவினர் உங்கள் பதில்களை ஆங்கிலத்தில் படிக்கலாம்.",
    ],
  ],
  meetNote: "பதில் தெரியவில்லை என்றால், இருந்தால் “உறுதியில்லை” என்பதைத் தேர்ந்தெடுக்கவும்.",
  next: "தொடரவும்",
  changeLanguage: "← மொழியை மாற்றவும்",
  ask: "Lantern-ஐக் கேளுங்கள்",
  generate: "சுருக்கத்தை உருவாக்கு →",
  yes: {
    past_medical_history: "ஆம், மருத்துவ நிலைகள் உள்ளன",
    medications: "ஆம், மருந்துகள் எடுக்கிறார்",
    allergies: "ஆம், ஒவ்வாமை உள்ளது",
  },
  yesSub: "விவரங்களை ஒப்படைப்பில் சேர்க்கவும்",
  none: "இல்லை என உறுதி",
  noneSub: "நோயாளிக்கு இல்லை என்பது உங்களுக்குத் தெரியும்",
  unsure: "உறுதியில்லை / தெரியாது",
  unsureSub: "இப்போது உங்களால் உறுதிப்படுத்த முடியாது",
};

const bn: ShellCopy = {
  meetBubble: "আমি আপনাকে এক ধাপ এক ধাপ করে সাহায্য করব।",
  meetTitle: "Lantern-এর সঙ্গে পরিচিত হোন",
  meetPoints: [
    ["আপনার ভাষায় ট্যাপ করুন বা বলুন", "কণ্ঠ বা স্পর্শ দিয়ে উত্তর দিন।"],
    [
      "সমস্যা, ওষুধ ও অ্যালার্জির কথা জানান",
      "অ্যাম্বুলেন্সের অপেক্ষায় থাকাকালীন আপনি যা জানেন তা জানান।",
    ],
    [
      "প্যারামেডিকদের ইংরেজি সারাংশ দেখান",
      "ক্রুরা আপনার উত্তর ইংরেজিতে পড়তে পারবেন।",
    ],
  ],
  meetNote: "উত্তর না জানলে, থাকলে “নিশ্চিত নই” বেছে নিন।",
  next: "চালিয়ে যান",
  changeLanguage: "← ভাষা পরিবর্তন করুন",
  ask: "Lantern-কে জিজ্ঞাসা করুন",
  generate: "সারাংশ তৈরি করুন →",
  yes: {
    past_medical_history: "হ্যাঁ, স্বাস্থ্যসমস্যা আছে",
    medications: "হ্যাঁ, ওষুধ খাচ্ছেন",
    allergies: "হ্যাঁ, অ্যালার্জি আছে",
  },
  yesSub: "হ্যান্ডঅফে বিস্তারিত যোগ করুন",
  none: "নিশ্চিতভাবে নেই",
  noneSub: "আপনি জানেন রোগীর নেই",
  unsure: "নিশ্চিত নই / জানি না",
  unsureSub: "এখনই আপনি নিশ্চিত করতে পারছেন না",
};

const tl: ShellCopy = {
  meetBubble: "Gagabayan kita, isang hakbang sa bawat pagkakataon.",
  meetTitle: "Kilalanin si Lantern",
  meetPoints: [
    ["Mag-tap o magsalita sa wika mo", "Sumagot gamit ang boses o pagpindot."],
    [
      "Ibahagi ang problema, gamot at allergy",
      "Ibahagi ang alam mo habang naghihintay ng ambulansya.",
    ],
    [
      "Ipakita ang English na buod sa mga paramedic",
      "Mababasa ng crew ang mga sagot mo sa English.",
    ],
  ],
  meetNote:
    "Kung hindi mo alam ang sagot, piliin ang “Hindi sigurado” kung mayroon.",
  next: "Magpatuloy",
  changeLanguage: "← Palitan ang wika",
  ask: "Magtanong kay Lantern",
  generate: "Gumawa ng buod →",
  yes: {
    past_medical_history: "Oo, may kondisyon",
    medications: "Oo, umiinom ng gamot",
    allergies: "Oo, may allergy",
  },
  yesSub: "Magdagdag ng detalye sa handoff",
  none: "Kumpirmadong wala",
  noneSub: "Alam mong wala ang pasyente",
  unsure: "Hindi sigurado / Hindi alam",
  unsureSub: "Hindi mo ito makukumpirma ngayon",
};

const id: ShellCopy = {
  meetBubble: "Saya akan memandu Anda, selangkah demi selangkah.",
  meetTitle: "Kenali Lantern",
  meetPoints: [
    [
      "Ketuk atau bicara dalam bahasa Anda",
      "Jawab dengan suara atau sentuhan.",
    ],
    [
      "Sampaikan keluhan, obat, dan alergi",
      "Sampaikan yang Anda ketahui sambil menunggu ambulans.",
    ],
    [
      "Tunjukkan ringkasan bahasa Inggris kepada paramedis",
      "Petugas dapat membaca jawaban Anda dalam bahasa Inggris.",
    ],
  ],
  meetNote:
    "Jika Anda tidak tahu jawabannya, pilih “Tidak yakin” jika tersedia.",
  next: "Lanjutkan",
  changeLanguage: "← Ganti bahasa",
  ask: "Tanya Lantern",
  generate: "Buat ringkasan →",
  yes: {
    past_medical_history: "Ya, punya penyakit",
    medications: "Ya, minum obat rutin",
    allergies: "Ya, punya alergi",
  },
  yesSub: "Tambahkan rincian ke serah terima",
  none: "Dipastikan tidak ada",
  noneSub: "Anda tahu pasien tidak memilikinya",
  unsure: "Tidak yakin / Tidak tahu",
  unsureSub: "Saat ini Anda tidak bisa memastikan",
};

const copies: Record<Language, ShellCopy> = { en, zh, ms, ta, bn, tl, id };
export const shellCopy = (language: Language): ShellCopy => copies[language];
