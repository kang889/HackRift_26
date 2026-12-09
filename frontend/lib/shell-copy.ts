import type { Language } from "./types.ts";

// Short interface text added with the Figma screens. DRAFT translations: they
// are interface wording only (the patient still confirms every answer in the
// reviewed flow) but need a fluent speaker's review before real use.
export type ShellCopy = {
  slides: [title: string, body: string][];
  skip: string;
  next: string;
  start: string;
  eyebrow: Record<string, string>;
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
  slides: [
    [
      "Speak or tap in your language",
      "Answer easily using your voice or touch. Every question can be read aloud.",
    ],
    [
      "Share essentials & 'Not Sure'",
      "Tell us about current symptoms, medicines, and allergies. If you don't know, choosing 'Not Sure' is always okay.",
    ],
    [
      "Show summary to paramedics",
      "Your answers automatically generate an English summary for the arriving ambulance crew.",
    ],
  ],
  skip: "SKIP",
  next: "NEXT",
  start: "GET STARTED",
  eyebrow: {
    chief_complaint: "What happened",
    onset: "Symptom onset",
    pain_location_severity: "Location",
    past_medical_history: "Medical history",
    medications: "Medication history",
    allergies: "Allergy history",
  },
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
  slides: [
    ["用您的语言说话或点按", "用语音或触摸轻松作答。每个问题都可以朗读出来。"],
    [
      "分享要点与“不确定”",
      "告诉我们目前的症状、药物和过敏情况。如果不知道，选择“不确定”也完全可以。",
    ],
    [
      "向急救人员出示摘要",
      "您的回答会自动生成英文摘要，供抵达的救护人员查看。",
    ],
  ],
  skip: "跳过",
  next: "下一步",
  start: "开始",
  eyebrow: {
    chief_complaint: "发生了什么",
    onset: "症状开始时间",
    pain_location_severity: "位置",
    past_medical_history: "病史",
    medications: "用药史",
    allergies: "过敏史",
  },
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
  slides: [
    [
      "Cakap atau ketik dalam bahasa anda",
      "Jawab dengan mudah menggunakan suara atau sentuhan. Setiap soalan boleh dibacakan.",
    ],
    [
      "Kongsi perkara penting & “Tidak pasti”",
      "Beritahu kami tentang gejala semasa, ubat dan alahan. Jika anda tidak tahu, memilih “Tidak pasti” sentiasa dibenarkan.",
    ],
    [
      "Tunjukkan ringkasan kepada paramedik",
      "Jawapan anda menjana ringkasan bahasa Inggeris secara automatik untuk krew ambulans yang tiba.",
    ],
  ],
  skip: "LANGKAU",
  next: "SETERUSNYA",
  start: "MULAKAN",
  eyebrow: {
    chief_complaint: "Apa yang berlaku",
    onset: "Permulaan gejala",
    pain_location_severity: "Lokasi",
    past_medical_history: "Sejarah perubatan",
    medications: "Sejarah ubat",
    allergies: "Sejarah alahan",
  },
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
  slides: [
    [
      "உங்கள் மொழியில் பேசவும் அல்லது தட்டவும்",
      "குரல் அல்லது தொடுதல் மூலம் எளிதாகப் பதிலளிக்கவும். ஒவ்வொரு கேள்வியையும் சத்தமாக வாசிக்க முடியும்.",
    ],
    [
      "முக்கியமானவற்றைப் பகிருங்கள் & “உறுதியில்லை”",
      "தற்போதைய அறிகுறிகள், மருந்துகள், ஒவ்வாமைகள் பற்றி எங்களிடம் கூறுங்கள். தெரியவில்லை என்றால் “உறுதியில்லை” என்பதைத் தேர்ந்தெடுப்பது எப்போதும் சரியே.",
    ],
    [
      "சுருக்கத்தை மருத்துவ உதவியாளர்களிடம் காட்டுங்கள்",
      "உங்கள் பதில்களிலிருந்து வரும் ஆம்புலன்ஸ் குழுவுக்கான ஆங்கிலச் சுருக்கம் தானாக உருவாகும்.",
    ],
  ],
  skip: "தவிர்",
  next: "அடுத்து",
  start: "தொடங்கு",
  eyebrow: {
    chief_complaint: "என்ன நடந்தது",
    onset: "அறிகுறி தொடக்கம்",
    pain_location_severity: "இடம்",
    past_medical_history: "மருத்துவ வரலாறு",
    medications: "மருந்து வரலாறு",
    allergies: "ஒவ்வாமை வரலாறு",
  },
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
  slides: [
    [
      "আপনার ভাষায় বলুন বা ট্যাপ করুন",
      "কণ্ঠ বা স্পর্শ দিয়ে সহজেই উত্তর দিন। প্রতিটি প্রশ্ন জোরে পড়ে শোনানো যায়।",
    ],
    [
      "প্রয়োজনীয় তথ্য ও “নিশ্চিত নই”",
      "বর্তমান লক্ষণ, ওষুধ ও অ্যালার্জি সম্পর্কে জানান। না জানলে “নিশ্চিত নই” বেছে নেওয়া সবসময়ই ঠিক।",
    ],
    [
      "প্যারামেডিকদের সারাংশ দেখান",
      "আপনার উত্তর থেকে আসা অ্যাম্বুলেন্স ক্রুর জন্য ইংরেজি সারাংশ নিজে থেকেই তৈরি হয়।",
    ],
  ],
  skip: "এড়িয়ে যান",
  next: "পরবর্তী",
  start: "শুরু করুন",
  eyebrow: {
    chief_complaint: "কী ঘটেছে",
    onset: "লক্ষণ শুরু",
    pain_location_severity: "অবস্থান",
    past_medical_history: "চিকিৎসা ইতিহাস",
    medications: "ওষুধের ইতিহাস",
    allergies: "অ্যালার্জির ইতিহাস",
  },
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
  slides: [
    [
      "Magsalita o mag-tap sa wika mo",
      "Madaling sumagot gamit ang boses o pagpindot. Mababasa nang malakas ang bawat tanong.",
    ],
    [
      "Ibahagi ang mahahalaga at “Hindi sigurado”",
      "Sabihin sa amin ang kasalukuyang sintomas, gamot at allergy. Kung hindi mo alam, laging okay ang pumili ng “Hindi sigurado”.",
    ],
    [
      "Ipakita ang buod sa mga paramedic",
      "Awtomatikong gagawa ng English na buod mula sa mga sagot mo para sa dumarating na ambulance crew.",
    ],
  ],
  skip: "LAKTAWAN",
  next: "SUSUNOD",
  start: "SIMULAN",
  eyebrow: {
    chief_complaint: "Ano ang nangyari",
    onset: "Simula ng sintomas",
    pain_location_severity: "Lokasyon",
    past_medical_history: "Kasaysayang medikal",
    medications: "Kasaysayan ng gamot",
    allergies: "Kasaysayan ng allergy",
  },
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
  slides: [
    [
      "Bicara atau ketuk dalam bahasa Anda",
      "Jawab dengan mudah menggunakan suara atau sentuhan. Setiap pertanyaan dapat dibacakan.",
    ],
    [
      "Sampaikan hal penting & “Tidak yakin”",
      "Ceritakan gejala saat ini, obat, dan alergi. Jika tidak tahu, memilih “Tidak yakin” selalu boleh.",
    ],
    [
      "Tunjukkan ringkasan kepada paramedis",
      "Jawaban Anda otomatis dibuat menjadi ringkasan bahasa Inggris untuk petugas ambulans yang tiba.",
    ],
  ],
  skip: "LEWATI",
  next: "LANJUT",
  start: "MULAI",
  eyebrow: {
    chief_complaint: "Apa yang terjadi",
    onset: "Awal gejala",
    pain_location_severity: "Lokasi",
    past_medical_history: "Riwayat medis",
    medications: "Riwayat obat",
    allergies: "Riwayat alergi",
  },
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
